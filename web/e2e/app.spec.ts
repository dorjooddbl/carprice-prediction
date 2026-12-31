import { expect, test, type Page } from "@playwright/test";

const button = (p: Page, name: string) => p.getByRole("button", { name, exact: true });
const plate = (p: Page) => p.locator(".plate");
const ask = (p: Page) => p.getByLabel(/^Хэдээр зарж байна вэ|^What is the asking price/).first();
const km = (p: Page) => p.getByRole("textbox", { name: /^Хэдэн км/ }).first();
const slide = (p: Page, name: RegExp, v: number) => p.getByRole("slider", { name }).first().fill(`${v}`);

/** Утсан дээр засах талбар доороос гарч ирдэг цонхонд байна */
const edit = async (p: Page) => {
  const open = p.locator(".btn.edit");
  await expect(plate(p)).toBeVisible();
  if (await open.isVisible()) await open.click();
};
const PRIUS = "/?brand=Toyota&model=Prius 41&year=2013&import=2026&km=170000";

let errors: string[] = [];
test.beforeEach(async ({ page }) => {
  errors = [];
  page.on("pageerror", (e) => errors.push(e.message));
  page.on("console", (m) => { if (m.type() === "error" && !m.text().includes("Failed to load resource")) errors.push(m.text()); });
});
test.afterEach(async ({ page }) => {
  expect(errors).toEqual([]);
  expect(await page.evaluate(() => document.documentElement.scrollWidth - innerWidth)).toBeLessThanOrEqual(0); // хажуу тийш гүйхгүй
});

test("гурван алхмаар үнэ, дүгнэлт гарна", async ({ page }) => {
  await page.goto("/");
  await button(page, "Toyota Prius 41").click();
  await expect(page.getByText("2-р алхам")).toBeVisible();
  await slide(page, /^Хэдэн онд үйлдвэрлэсэн/, 2015);
  await button(page, "Үнийг харах").click();
  await expect(page.locator(".what")).toContainText("Toyota Prius 41, 2015 он");
  await expect(page.locator(".verdict")).toHaveCount(0);
  await edit(page);
  await ask(page).fill("500");
  await expect(page.locator(".verdict")).toContainText("Үнэтэй байна");
  await ask(page).fill("1");
  await expect(page.locator(".verdict")).toContainText("Хямд байна");
  await ask(page).fill("");
  await expect(page.locator(".verdict")).toHaveCount(0);
  await expect(page.locator(".ads a").first()).toHaveAttribute("href", /unegui\.mn/);
});

test("хайлтаар ховор машин ч олдож, үнэлэгдэнэ", async ({ page }) => {
  await page.goto("/");
  for (const [text, name] of [["dolphin", "BYD Dolphin"], ["toyota бусад", "Toyota (бусад загвар)"]]) {
    const box = page.getByRole("combobox", { name: "Машинаа хайх" });
    await box.fill(text);
    await box.press("Enter");
    await button(page, "Үнийг харах").click();
    await expect(page.locator(".what")).toContainText(name);
    await edit(page);
    await button(page, "Өөр машин үзэх").click();
  }
  await page.getByRole("combobox", { name: "Машинаа хайх" }).fill("qqq");
  await expect(page.getByText("Ийм машин олдсонгүй")).toBeVisible();
});

test("гүйлтийн талбар, гулсуур бие биеэ дагана", async ({ page }) => {
  await page.goto("/");
  await button(page, "Toyota Prius 41").click();
  await km(page).fill("137250");
  await km(page).blur();
  await expect(km(page)).toHaveValue("137,250");
  await expect(page.getByRole("slider", { name: /^Гүйлт/ }).first()).toHaveValue("135");
  await slide(page, /^Гүйлт/, 90);
  await expect(km(page)).toHaveValue("90,000");
  await km(page).fill("137");
  await expect(page.getByText("137000 гэж оруулаарай").first()).toBeVisible();
  await km(page).fill("700 000");
  await button(page, "Үнийг харах").click();
  await expect(page.locator(".what")).toContainText("700,000 км");
});

test("орж ирсэн он үйлдвэрлэсэн оноос өмнө болохгүй", async ({ page }) => {
  await page.goto("/");
  await button(page, "Toyota Prius 41").click();
  await slide(page, /^Хэдэн онд үйлдвэрлэсэн/, 2014);
  await page.getByText("Тийм", { exact: true }).first().click();
  await slide(page, /^Хэдэн онд Монголд/, 2015);
  await slide(page, /^Хэдэн онд үйлдвэрлэсэн/, 2018);
  await expect(page.getByRole("slider", { name: /^Хэдэн онд Монголд/ }).first()).toHaveValue("2018");
});

test("зарын холбоосоор бөглөнө, буруу холбоост тусламж өгнө", async ({ page }) => {
  await page.goto("/");
  await page.getByLabel("Зарын холбоос").fill("https://example.com/");
  await button(page, "Зарыг шалгах").click();
  await expect(page.locator(".alert")).toContainText("таньсангүй");
  await page.getByLabel("Зарын холбоос").fill("https://www.unegui.mn/adv/1_toyota-land-cruiser-prado-150-2018-2023/");
  await button(page, "Зарыг шалгах").click();
  await expect(page.getByText("Зараас бөглөлөө")).toBeVisible();
  await expect(page.getByRole("heading", { name: "Toyota Land Cruiser Prado 150" })).toBeVisible();
  await expect(page.getByRole("slider", { name: /^Хэдэн онд Монголд/ }).first()).toHaveValue("2023");
});

test("хаяг нь ижил үр дүнг дахин нээнэ", async ({ page, context }) => {
  await page.goto("/");
  await button(page, "Toyota Harrier").click();
  await km(page).fill("83400");
  await page.getByText("Тийм", { exact: true }).first().click();
  await ask(page).fill("41,5");
  await button(page, "Үнийг харах").click();
  await edit(page);
  await page.getByText("Нарийн үзүүлэлт").click();
  await page.getByLabel("Гадна өнгө").selectOption("Улаан");
  await page.getByRole("textbox", { name: "Мотор (литр)" }).fill("3.0");
  await expect(page).toHaveURL(/color=Red.*engine=3/);
  await expect(page.locator(".busy")).toHaveCount(0);
  const price = await plate(page).getAttribute("aria-label");
  const other = await context.newPage();
  await other.goto(page.url());
  await expect(plate(other)).toHaveAttribute("aria-label", price!);
  await expect(other.locator(".what")).toContainText("83,400 км");
  await expect(ask(other)).toHaveValue("41.5");
  await expect(other).toHaveTitle(/Toyota Harrier/);
});

test("эвдэрхий холбоос аюулгүй", async ({ page }) => {
  for (const q of ["brand=Toyota", "brand=X&model=Y", "brand=Toyota&brand=X&model=Prius 41"]) {
    await page.goto(`/?${q}`);
    await expect(page.getByRole("heading", { name: "Ямар машин бэ?" })).toBeVisible();
  }
  await page.goto("/?brand=Toyota&model=Prius 41&year=abc&km=-5&ask=nan&fuel=zzz&engine=inf");
  await expect(page.locator(".what")).toContainText("Prius 41");
});

test("хөтчийн буцах товч алхмаар буцна", async ({ page }) => {
  await page.goto("/");
  await button(page, "Toyota Prius 41").click();
  await slide(page, /^Гүйлт/, 95);
  await button(page, "Үнийг харах").click();
  await expect(page.locator(".what")).toContainText("95,000 км");
  await page.goBack();
  await expect(km(page)).toHaveValue("95,000");
  await page.goBack();
  await expect(page.getByRole("heading", { name: "Ямар машин бэ?" })).toBeVisible();
});

test("англи хувилбарт монгол үг үлдэхгүй, хэл горим солиход машин хэвээр", async ({ page }) => {
  await page.goto("/");
  const cyrillic = async () => (await page.locator(".app").innerText()).split("\n").filter((x) => /[\u0400-\u04ff]/.test(x) && x !== "МН");
  await button(page, "Switch to English").click();
  expect(await cyrillic()).toEqual([]);
  await button(page, "Toyota Prius 41").click();
  await ask(page).fill("20");
  expect(await cyrillic()).toEqual([]);
  await button(page, "Show the price").click();
  await expect(plate(page)).toBeVisible();
  await edit(page);
  await page.getByText("More details").click();
  expect(await cyrillic()).toEqual([]);
  if (await button(page, "Done").isVisible()) await button(page, "Done").click();
  for (const name of ["Compare", "Good deals", "About"]) {
    await page.getByRole("tab", { name }).click();
    if (name === "Compare") await expect(page.getByText(/is worth .* more/)).toBeVisible();
    if (name === "About") await page.getByText("For specialists").click();
    expect(await cyrillic()).toEqual([]);
  }
  await page.getByRole("tab", { name: "Get a price" }).click();
  const app = page.locator(".app");
  await expect(app).toHaveAttribute("data-theme", "dark");
  await button(page, "Day mode").click();
  await expect(app).toHaveAttribute("data-theme", "light");
  await button(page, "Монгол хэл рүү шилжих").click();
  await expect(ask(page)).toHaveValue("20");
  await expect(page).toHaveURL(/theme=light/);
  await page.reload();
  await expect(app).toHaveAttribute("data-theme", "light");
});

test("харьцуулалт сонгосон машинаас эхэлж, солиход шинэчлэгдэнэ", async ({ page }) => {
  await page.goto("/");
  await button(page, "Toyota Prius 41").click();
  await page.getByRole("tab", { name: "Харьцуулах" }).click();
  await expect(page.locator(".lap .say").first()).toContainText("Toyota Prius 41");
  const second = page.getByRole("combobox", { name: "2-р машин" });
  await second.fill("prius 41");
  await page.getByRole("option", { name: "Toyota Prius 41" }).click();
  await expect(page.getByText("бараг ижил үнэтэй")).toBeVisible();
});

test("хямд зарын шүүлтүүр хоосон үед тайлбарлана", async ({ page }) => {
  await page.goto("/");
  await page.getByRole("tab", { name: "Хямд зар" }).click();
  await expect(page.locator("#view2 .ads a")).toHaveCount(12);
  await page.getByLabel("Ямар марк?").selectOption("Volvo");
  await slide(page, /^Хэдэн сая/, 10);
  await expect(page.getByText("Ийм зар олдсонгүй")).toBeVisible();
});

test("API унтаж байсан бол сэртэл нь өөрөө хүлээнэ", async ({ page }) => {
  let calls = 0;
  await page.route("**/api/price", (r) => (++calls === 1 ? r.fulfill({ status: 503, body: "waking" }) : r.continue()));
  let pings = 0;
  await page.route("**/api/health", (r) => (++pings === 1 ? r.fulfill({ status: 502, body: "waking" }) : r.continue()));
  await page.goto("/?brand=Toyota&model=Prius+41&year=2013&import=2026&km=170000");
  await expect(page.locator(".plate").first()).toBeVisible({ timeout: 15_000 });
  await expect(button(page, "Дахин оролдох")).toHaveCount(0);
  expect(calls).toBeGreaterThan(1);
  await expect.poll(() => pings).toBe(2);
});

test("API унасан ч сайт унахгүй, дахин оролдоно", async ({ page }) => {
  await page.route("**/api/price", (r) => r.abort());
  await page.goto("/?brand=Toyota&model=Prius 41");
  await expect(page.getByText("Үнийг тооцож чадсангүй")).toBeVisible();
  await page.unroute("**/api/price");
  await button(page, "Дахин оролдох").click();
  await expect(plate(page)).toBeVisible();
});

test("машины хуудас: үнэ нь сайтынхтай ижил, график, зар, холбоостой", async ({ page }) => {
  await page.goto("/toyota-prius-41");
  await expect(page).toHaveTitle(/^Toyota Prius 41 үнэ/);
  await expect(page.locator(".years .ad")).toHaveCount(91);
  await page.locator(".years svg").hover();
  await expect(page.locator(".years .tip")).toContainText(/20\d\d он: .* зар/);
  await page.getByText("Хүснэгтээр харах").click();
  await expect(page.getByRole("row", { name: /^2013/ })).toContainText("170,000 км");
  await expect(page.locator(".ads a").first()).toHaveAttribute("href", /unegui\.mn/);
  const price = await plate(page).getAttribute("aria-label");
  await page.getByRole("link", { name: "Өөрийн машинаа бодуулах" }).click();
  await expect(page.locator(".what")).toContainText("Toyota Prius 41, 2013 он, 170,000 км");
  await expect(plate(page)).toHaveAttribute("aria-label", price!);
  await page.getByRole("link", { name: /он бүрийн үнэ, бүх мэдээлэл/ }).click();
  await expect(page).toHaveURL(/\/toyota-prius-41$/);
});

test("машины хуудас англиар бүрэн, хэл горим дагаж явна, буруу хаяг 404", async ({ page }) => {
  await page.goto("/bmw-3-series?lang=en&theme=light");
  await expect(page.getByRole("heading", { level: 1 })).toHaveText("BMW 3 Series price in Mongolia");
  expect((await page.locator(".app").innerText()).split("\n").filter((x) => /[\u0400-\u04ff]/.test(x) && x !== "МН")).toEqual([]);
  await page.getByRole("link", { name: "Compare" }).click();
  await expect(page.getByRole("tab", { name: "Compare" })).toHaveAttribute("aria-selected", "true");
  await expect(page.locator(".app")).toHaveAttribute("data-theme", "light");
  await page.getByRole("link", { name: "Prices for every car" }).click();
  await page.getByRole("link", { name: "Lexus RX 450", exact: true }).click();
  await expect(page).toHaveURL(/lexus-rx-450\?lang=en&theme=light/);
  expect((await page.request.get("/no-such-car")).status()).toBe(404);
});

test("sitemap дахь хуудас бүр нээгдэнэ", async ({ request }, info) => {
  test.skip(info.project.name === "phone", "дэлгэцээс хамаарахгүй");
  const urls = [...(await (await request.get("/sitemap.xml")).text()).matchAll(/<loc>([^<]+)/g)].map((m) => new URL(m[1]).pathname);
  expect(urls.length).toBeGreaterThan(80);
  expect(new Set(urls).size).toBe(urls.length);
  const codes = await Promise.all(urls.map(async (u) => [u, (await request.get(u)).status()]));
  expect(codes.filter(([, c]) => c !== 200)).toEqual([]);
});

test("хуваалцах зураг: холбоос бүр өөрийн зурагтай, эвдэрхий утганд унахгүй", async ({ page }) => {
  const image = async (path: string) => {
    await page.goto(path);
    const u = new URL((await page.locator('meta[property="og:image"]').getAttribute("content"))!);
    const r = await page.request.get(u.pathname + u.search);
    expect(r.status()).toBe(200);
    expect(r.headers()["content-type"]).toBe("image/png");
    return (await r.body()).toString("base64");
  };
  const all = [await image("/"), await image("/toyota-prius-41"), await image(`${PRIUS}&ask=16`), await image(`${PRIUS}&ask=60`), await image(`${PRIUS}&lang=en`)];
  expect(new Set(all).size).toBe(all.length);
  for (const q of ["car=nope", "brand=X&model=Y", "brand=Toyota&model=Prius 41&year=abc&ask=nan"]) expect((await page.request.get(`/og?${q}`)).status()).toBe(200);
});

test("машинаа хадгалж, дахин нээхэд үлдэж, хоёрыг харьцуулна", async ({ page }) => {
  await page.goto(`${PRIUS}&ask=60`);
  await button(page, "Хадгалах").click();
  await expect(button(page, "Хадгалсан")).toHaveAttribute("aria-pressed", "true");
  for (const m of ["lexus-rx-450", "toyota-harrier"]) {
    await page.goto(`/${m}`);
    await button(page, "Хадгалах").click();
  }
  await page.getByRole("link", { name: "Хадгалсан машинууд: 3" }).click();
  const rows = page.locator(".saved li");
  await expect(rows).toHaveCount(3);
  await expect(rows.filter({ hasText: "Prius 41" })).toContainText("үнэтэй");
  await expect(rows.first()).toContainText("сая ₮");
  await expect(button(page, "Хоёрыг харьцуулах")).toBeDisabled();
  await rows.nth(0).getByRole("checkbox").check();
  await rows.nth(1).getByRole("checkbox").check();
  await button(page, "Хоёрыг харьцуулах").click();
  await expect(page.locator(".lap .say").first()).toContainText("Toyota Harrier");
  await expect(page.locator(".lap .say").last()).toContainText("Lexus RX 450");
  await page.reload();
  await page.getByRole("button", { name: "Хадгалсан машинууд: 3" }).click();
  await page.getByRole("button", { name: /Toyota Harrier.*хасах/ }).click();
  await expect(rows).toHaveCount(2);
  await rows.filter({ hasText: "Prius 41" }).locator(".open").click();
  await expect(page.locator(".what")).toContainText("Prius 41");
  await expect(page.locator(".verdict")).toContainText("Үнэтэй байна");
});

test("эвдэрхий хадгалсан өгөгдөл сайтыг унагахгүй", async ({ page }) => {
  await page.addInitScript(() => localStorage.setItem("takh-saved", '["brand=X&model=Y", 5, "brand=Toyota&model=Prius+41"]'));
  await page.goto("/?tab=saved");
  await expect(page.locator(".saved li")).toHaveCount(1);
  await expect(page.locator(".saved b")).toContainText("сая");
});

test("цэс утсан дээр доод талд тогтож, компьютер дээр дээрээ үлдэнэ", async ({ page }, info) => {
  const phone = info.project.name === "phone", height = page.viewportSize()!.height;
  const tabs = page.locator(".tabs");
  for (const path of [`${PRIUS}&ask=24`, "/toyota-prius-41"]) {
    await page.goto(path);
    await expect(page.locator(".plate").first()).toBeVisible();
    await page.evaluate(() => window.scrollTo(0, 600));
    if (!phone) { await expect(tabs).not.toBeInViewport(); continue; }
    const box = (await tabs.boundingBox())!;
    expect(Math.round(box.y + box.height)).toBe(height);
  }
  if (!phone) return;
  await page.goto(`${PRIUS}&ask=24`);
  const [button, bar] = [(await page.locator(".btn.edit").boundingBox())!, (await tabs.boundingBox())!];
  expect(button.y + button.height).toBeLessThan(bar.y);
  await page.evaluate(() => window.scrollTo(0, 900));
  await page.getByRole("tab", { name: "Хямд зар" }).click();
  await expect.poll(() => page.evaluate(() => window.scrollY)).toBe(0);
});

test("утсан дээр засах цонх: үнэ харагдсан хэвээр, «буцах» товчоор хаагдана", async ({ page }, info) => {
  test.skip(info.project.name !== "phone", "зөвхөн утсанд");
  await page.goto(`${PRIUS}&ask=24`);
  await edit(page);
  const mini = page.locator(".mini"), sheet = page.locator(".sheet");
  await expect(mini).toBeInViewport({ ratio: 1 });
  const before = await mini.locator("b").innerText();
  await slide(page, /^Хэдэн онд үйлдвэрлэсэн/, 2017);
  await expect(mini.locator("b")).not.toHaveText(before);
  await expect(mini).toContainText("Хямд");
  await page.goBack();
  await expect(sheet).toBeHidden();
  await expect(page.locator(".what")).toContainText("2017 он");
  await expect(page).toHaveURL(/year=2017/);
  await page.locator(".btn.edit").click();
  await button(page, "Болсон").click();
  await expect(sheet).toBeHidden();
  await expect(page.locator(".btn.edit")).toBeFocused();
  await expect(mini).toHaveCount(0);
  await page.locator(".foot").scrollIntoViewIfNeeded();
  await expect(mini).toBeInViewport();
});

test("хуудас ачаалагдаж дуусаагүй үед бичсэн нэр алдагдахгүй", async ({ page }) => {
  let release = () => {};
  const loaded = new Promise<void>((r) => { release = r; });
  await page.route("**/_next/static/**/*.js", async (r) => { await loaded; await r.continue(); });
  await page.goto("/", { waitUntil: "commit" });
  const box = page.getByRole("combobox", { name: "Машинаа хайх" });
  await box.fill("dolphin");
  release();
  await expect(page.getByRole("option", { name: /BYD Dolphin/ })).toBeVisible();
  await expect(box).toHaveValue("dolphin");
  await box.press("Enter");
  await expect(page.getByRole("heading", { name: "BYD Dolphin" })).toBeVisible();
});
