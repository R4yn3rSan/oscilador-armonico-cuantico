const { chromium } = require("playwright");
const assert = require("node:assert/strict");
(async () => {
  const browser = await chromium.launch({ channel: process.platform === "win32" ? "msedge" : undefined });
  try {
    const p = await browser.newPage({ viewport: { width: 1440, height: 980 } });
    const errors = [];
    p.on("pageerror", (e) => {
      console.log(e);
      errors.push(e);
    });
    p.on("console", (m) => {
      if (m.type() === "error") console.log(m.text());
    });
    await p.goto(process.env.BASE_URL || "http://127.0.0.1:8000");
    const ready = (n) =>
      p.waitForFunction(
        (n) =>
          document.querySelectorAll(".js-plotly-plot").length === n &&
          !document.querySelector("form").inert,
        n,
        { timeout: 10000 },
      );
    await ready(8);
    await p.screenshot({ path: "desktop.png" });
    const plot=p.locator(".plot").first()
    await plot.hover()
    const downloaded=p.waitForEvent("download",{timeout:5000})
    await plot.locator(".modebar-btn").first().click()
    const picture=await downloaded
    assert.match(picture.suggestedFilename(),/\.png$/)
    assert.equal(await picture.failure(),null)
    const second=p.locator("#rows .row").nth(1).locator("input").first()
    await second.fill("0")
    assert(await second.evaluate(el=>!el.validity.valid))
    await second.fill("1")
    const prob=p.locator("#rows .row").first().locator("input").nth(1)
    await prob.fill("80")
    assert(await p.evaluate(()=>!document.querySelector("form").checkValidity()))
    await prob.fill("50")
    await p.click("#read");
    await p.waitForSelector(".katex");
    await p.click("#closeTheory");
    await p.click("#plus");
    assert.equal(
      await p.locator(".row input[readonly]").last().inputValue(),
      "0",
    );
    await p.click("#minus");
    await p.locator(".switch label").last().click();
    await p.click("#run");
    await ready(9);
    await p.evaluate(() =>
      Plotly.relayout(document.querySelector(".plot"), {
        "xaxis.range": [-3, 3],
      }),
    );
    await p.click("#next");
    assert.equal(await p.inputValue("#slider"), "1");
    await p.click("#prev");
    assert.equal(await p.inputValue("#slider"), "0");
    await p.selectOption("#speed", "4");
    await p.click("#play");
    await p.waitForFunction(() => +document.querySelector("#slider").value > 4);
    await p.click("#play");
    assert(
      await p.evaluate(() => {
        const graphs = [...document.querySelectorAll("#graphs .plot")];
        const t = graphs[2].data.at(-1).x[0];
        return (
          t > 0 &&
          graphs.slice(2).every((g) => g.data.at(-1).x[0] === t) &&
          graphs[0].layout.xaxis.range[0] === -3
        );
      }),
    );
    await p.click("#restart");
    await p.locator("#slider").press("End");
    assert.equal(await p.inputValue("#slider"), "240");
    await p.setViewportSize({ width: 390, height: 844 });
    await p.waitForTimeout(500);
    await p.screenshot({ path: "mobile.png" });
    assert(await p.evaluate(() => document.body.scrollWidth <= 390));
    await p.locator("#graphs").scrollIntoViewIfNeeded();
    await p.evaluate(() => document.querySelector("#graphs").scrollIntoView());
    await p.screenshot({ path: "curves.png" });
    await p.uncheck("#loop");
    await p.click("#prev");
    await p.click("#play");
    await p.waitForFunction(
      () => document.querySelector("#play").title === "Reproducir",
    );
    assert.equal(await p.inputValue("#slider"), "240");
    await p.setViewportSize({ width: 900, height: 940 });
    await p.waitForTimeout(400);
    assert(await p.evaluate(() => document.body.scrollWidth <= 900));
    await p.click("#reset");
    await ready(8);
    assert.deepEqual(errors, []);
    console.log("OK");
  } finally {
    await browser.close();
  }
})();


