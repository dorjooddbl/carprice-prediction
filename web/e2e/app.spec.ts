import { expect, test, type Page } from "@playwright/test";

const button = (p: Page, name: string) => p.getByRole("button", { name, exact: true });
const plate = (p: Page) => p.locator(".plate");
const ask = (p: Page) => p.getByLabel(/^Хэдээр зарж байна вэ|^What is the asking price/).first();
const km = (p: Page) => p.getByRole("textbox", { name: /^Хэдэн км/ }).first();
const slide = (p: Page, name: RegExp, v: number) => p.getByRole("slider", { name }).first().fill(`${v}`);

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
  await page.getByText("More details").click();
  expect(await cyrillic()).toEqual([]);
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

test("API унасан ч сайт унахгүй, дахин оролдоно", async ({ page }) => {
  await page.route("**/api/price", (r) => r.abort());
  await page.goto("/?brand=Toyota&model=Prius 41");
  await expect(page.getByText("Үнийг тооцож чадсангүй")).toBeVisible();
  await page.unroute("**/api/price");
  await button(page, "Дахин оролдох").click();
  await expect(plate(page)).toBeVisible();
});
