// Xiaohongshu search scraper - called by Python news-digest source
// Usage: node search_xhs.js <keyword> <page_size> <max_pages> <output_file> <cookie_file> [chrome_path]

const puppeteer = require("puppeteer-core");
const fs = require("fs");
const path = require("path");

// ======== Parse Args ========
const KEYWORD = process.argv[2];
const PAGE_SIZE = parseInt(process.argv[3]) || 20;
const MAX_PAGES = parseInt(process.argv[4]) || 2;
const OUTPUT_FILE = process.argv[5] || "xhs_result.json";
const COOKIE_FILE = process.argv[6] || "xhs_cookies.json";
const CHROME_PATH = process.argv[7] || (
    process.platform === "win32"
        ? "C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe"
        : process.platform === "darwin"
            ? "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
            : "/usr/bin/google-chrome"
);

if (!KEYWORD) {
    console.error("Usage: node search_xhs.js <keyword> [page_size] [max_pages] [output_file] [cookie_file] [chrome_path]");
    process.exit(1);
}

// ======== Main ========
async function main() {
    // Load saved cookies
    let savedCookies = [];
    if (fs.existsSync(COOKIE_FILE)) {
        try {
            savedCookies = JSON.parse(fs.readFileSync(COOKIE_FILE, "utf-8"));
            console.log("🍪 Loaded " + savedCookies.length + " saved cookies");
        } catch (e) {
            console.log("⚠️ Could not parse cookie file, starting fresh");
        }
    }

    const useHeadless = savedCookies.length > 0;

    console.log("🚀 Launching Chrome" + (useHeadless ? " (headless)" : " (visible - login needed)") + "...");

    const browser = await puppeteer.launch({
        executablePath: CHROME_PATH,
        headless: useHeadless ? "new" : false,
        args: [
            "--no-first-run",
            "--no-default-browser-check",
            "--disable-blink-features=AutomationControlled",
            "--no-sandbox",
            "--disable-setuid-sandbox",
            "--disable-dev-shm-usage",
            "--disable-web-security",
        ].filter(Boolean),
    });

    const page = await browser.newPage();
    await page.setViewport({ width: 1280, height: 900 });

    // Anti-detection
    await page.evaluateOnNewDocument(() => {
        Object.defineProperty(navigator, 'webdriver', { get: () => false });
        window.chrome = { runtime: {} };
    });

    // Restore cookies
    if (savedCookies.length > 0) {
        await page.setCookie(...savedCookies);
        console.log("✅ Cookies restored");
    }

    // Setup CDP network interception
    const cdp = await page.createCDPSession();
    await cdp.send('Network.enable');
    const apiResponses = [];

    cdp.on('Network.responseReceived', async (event) => {
        const url = event.response.url;
        if (url.includes('/api/sns/web/v') && (url.includes('search/notes') || url.includes('search/note'))) {
            try {
                const body = await cdp.send('Network.getResponseBody', { requestId: event.requestId });
                let data = body.body;
                if (typeof data === 'string') {
                    data = data.replace(/^\)\]\}'/, '');
                }
                const parsed = JSON.parse(data);
                apiResponses.push(parsed);
                console.log("📦 Captured API response: " + (parsed?.data?.items?.length || 0) + " items");
            } catch (e) {
                // Response body may not be available for all intercepted requests
            }
        }
    });

    // Navigate to search
    const searchUrl = "https://www.xiaohongshu.com/search_result?keyword="
        + encodeURIComponent(KEYWORD)
        + "&source=web_search_result_notes&sort=general";

    console.log("🔍 Searching: " + KEYWORD);
    await page.goto(searchUrl, { waitUntil: 'networkidle2', timeout: 30000 });
    await new Promise(r => setTimeout(r, 3000));

    // Check login state
    const pageText = await page.evaluate(() => document.body.innerText);
    const needLogin = pageText.includes('手机号登录');

    if (needLogin) {
        if (useHeadless) {
            console.log("⚠️ Cookies expired, need re-login.");
            await browser.close();

            // Re-launch in visible mode
            const browser2 = await puppeteer.launch({
                executablePath: CHROME_PATH,
                headless: false,
                args: [
                    "--no-first-run", "--no-default-browser-check",
                    "--disable-blink-features=AutomationControlled",
                    "--no-sandbox",
                ],
            });
            const page2 = await browser2.newPage();
            await page2.setViewport({ width: 1280, height: 900 });
            await page2.evaluateOnNewDocument(() => {
                Object.defineProperty(navigator, 'webdriver', { get: () => false });
            });
            await page2.goto("https://www.xiaohongshu.com/explore", { waitUntil: 'networkidle2', timeout: 30000 });

            console.log("🔐 Please log in to Xiaohongshu (scan QR code). Waiting 90 seconds...");
            await waitForLogin(page2);

            // Save new cookies
            const newCookies = await page2.cookies();
            fs.writeFileSync(COOKIE_FILE, JSON.stringify(newCookies, null, 2), "utf-8");
            console.log("💾 New cookies saved");

            // Re-navigate to search
            await page2.goto(searchUrl, { waitUntil: 'networkidle2', timeout: 30000 });
            await scrollLoad(page2, MAX_PAGES);

            // Get data from CDP on new page
            await setupCDPOnPage(page2, browser2, apiResponses, searchUrl, MAX_PAGES);

            await browser2.close();
        } else {
            console.log("🔐 Please log in to Xiaohongshu (scan QR code). Waiting...");
            await waitForLogin(page);

            // Save cookies
            const newCookies = await page.cookies();
            fs.writeFileSync(COOKIE_FILE, JSON.stringify(newCookies, null, 2), "utf-8");
            console.log("💾 Cookies saved to " + COOKIE_FILE);

            // Reload search page
            await page.goto(searchUrl, { waitUntil: 'networkidle2', timeout: 30000 });
            await scrollLoad(page, MAX_PAGES);
            await browser.close();
        }
    } else {
        console.log("✅ Already logged in");
        await scrollLoad(page, MAX_PAGES);
        await browser.close();
    }

    // ======== Process Results ========
    const allItems = [];
    const seen = new Set();

    for (const resp of apiResponses) {
        const items = resp?.data?.items || [];
        for (const item of items) {
            const id = item.id || item.note_card?.note_id;
            if (!id || seen.has(id)) continue;
            seen.add(id);

            const card = item.note_card || {};
            const info = card.interact_info || {};
            const user = card.user || {};

            allItems.push({
                id: id,
                title: card.display_title || '',
                url: 'https://www.xiaohongshu.com/explore/' + (item.id || id),
                author: user.nickname || user.nick_name || '',
                type: card.type === 'video' ? 'video' : 'image',
                likes: parseInt(info.liked_count) || 0,
                collects: parseInt(info.collected_count) || 0,
                comments: parseInt(info.comment_count) || 0,
                shares: parseInt(info.shared_count) || 0,
                published: (card.corner_tag_info || []).find(t => t.type === 'publish_time')?.text || '',
                cover: card.cover?.url_default || '',
            });
        }
    }

    // Write output
    fs.writeFileSync(OUTPUT_FILE, JSON.stringify(allItems, null, 2), "utf-8");

    // Summary
    const totalLikes = allItems.reduce((s, i) => s + i.likes, 0);
    const totalComments = allItems.reduce((s, i) => s + i.comments, 0);

    console.log("\n" + "=".repeat(50));
    console.log("📊 Results for: " + KEYWORD);
    console.log("   Posts: " + allItems.length);
    console.log("   Total likes: " + totalLikes.toLocaleString());
    console.log("   Total comments: " + totalComments.toLocaleString());
    console.log("   Output: " + OUTPUT_FILE);
    console.log("=".repeat(50));

    if (allItems.length > 0) {
        console.log("\nTop 5 posts:");
        allItems.sort((a, b) => b.likes - a.likes).slice(0, 5).forEach((item, i) => {
            console.log("  " + (i + 1) + ". " + item.title.substring(0, 50));
            console.log("     👍" + item.likes.toLocaleString()
                + " ⭐" + item.collects.toLocaleString()
                + " 💬" + item.comments.toLocaleString()
                + " | " + item.author);
        });
    }

    console.log("\nDONE");
}

// ======== Helpers ========

async function waitForLogin(page) {
    for (let i = 0; i < 60; i++) {
        await new Promise(r => setTimeout(r, 2000));
        try {
            const text = await page.evaluate(() => document.body.innerText);
            if (!text.includes('手机号登录')) {
                console.log("✅ Login detected!");
                // Extra wait for page to stabilize
                await new Promise(r => setTimeout(r, 2000));
                return;
            }
        } catch (e) { /* page closed? */ }
        if (i % 10 === 0 && i > 0) {
            console.log("   Still waiting for login... (" + Math.round((60 - i) * 2) + "s remaining)");
        }
    }
    console.log("⚠️ Login timeout - continuing anyway");
}

async function scrollLoad(page, maxPages) {
    console.log("📜 Scrolling to load content...");
    for (let i = 0; i < maxPages * 4; i++) {
        await page.evaluate(() => window.scrollBy(0, 1000));
        await new Promise(r => setTimeout(r, 1200));
    }
    // Scroll back to top
    await page.evaluate(() => window.scrollTo(0, 0));
    await new Promise(r => setTimeout(r, 2000));
}

async function setupCDPOnPage(page, browser, apiResponses, searchUrl, maxPages) {
    const cdp = await page.createCDPSession();
    await cdp.send('Network.enable');

    cdp.on('Network.responseReceived', async (event) => {
        const url = event.response.url;
        if (url.includes('/api/sns/web/v') && (url.includes('search/notes') || url.includes('search/note'))) {
            try {
                const body = await cdp.send('Network.getResponseBody', { requestId: event.requestId });
                let data = body.body;
                if (typeof data === 'string') data = data.replace(/^\)\]\}'/, '');
                apiResponses.push(JSON.parse(data));
                console.log("📦 Captured API response: " + (JSON.parse(data)?.data?.items?.length || 0) + " items");
            } catch (e) {}
        }
    });
}

// ======== Run ========
main().catch(e => {
    console.error("FATAL:", e.message);
    process.exit(1);
});
