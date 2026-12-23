import { describe, expect, it } from "vitest";
import { changeListParams, readListParams, writeListParams } from "@/features/cases/list-params";
import { formatPaise, parseRupees } from "@/lib/money";
import { safePath } from "@/lib/safe-path";
import { caseAge, formatDateTime } from "@/lib/time";

describe("formatPaise", () => {
  it.each([
    [0, "₹0.00"],
    [5, "₹0.05"],
    [240000, "₹2,400.00"],
    [12500000, "₹1,25,000.00"],
    [9007199254740991, "₹9,00,71,99,25,47,409.91"],
  ])("writes %i paise as %s", (paise, text) => {
    expect(formatPaise(paise)).toBe(text);
  });

  it("refuses part of a paisa", () => {
    expect(() => formatPaise(10.5)).toThrow(RangeError);
  });
});

describe("parseRupees", () => {
  it.each([
    ["2400", 240000],
    [" ₹2,400.00 ", 240000],
    ["1,25,000.5", 12500050],
    ["125,000", 12500000],
    ["0.07", 7],
    // These two go wrong if floats are used.
    ["1.15", 115],
    ["90071992547409.91", 9007199254740991],
  ])("reads %j exactly", (text, paise) => {
    expect(parseRupees(text)).toBe(paise);
  });

  it.each(["", "abc", "-5", "1.234", "1,2", "24,00", "2.", ".5", "1e3", "90071992547409.92"])(
    "refuses %j",
    (text) => {
      expect(parseRupees(text)).toBeNull();
    },
  );
});

describe("times", () => {
  it("shows India time", () => {
    expect(formatDateTime("2026-12-21T13:12:00Z")).toBe("21 Dec 2026, 6:42 pm");
    expect(formatDateTime("2026-09-30T18:30:00Z")).toBe("1 Oct 2026, 12:00 am");
    expect(formatDateTime("2026-09-01T06:30:00Z")).toBe("1 Sep 2026, 12:00 pm");
  });

  it("works out age from the given time", () => {
    const now = Date.parse("2026-12-23T12:00:00Z");
    expect(caseAge("2026-12-23T11:59:40Z", now)).toBe("under 1 min");
    expect(caseAge("2026-12-23T11:15:00Z", now)).toBe("45 min");
    expect(caseAge("2026-12-23T11:00:00Z", now)).toBe("1 hour");
    expect(caseAge("2026-12-22T12:00:01Z", now)).toBe("23 hours");
    expect(caseAge("2026-12-20T12:00:00Z", now)).toBe("3 days");
    expect(caseAge("2026-12-23T12:00:05Z", now)).toBe("under 1 min");
  });
});

describe("safePath", () => {
  it("keeps pages of this site", () => {
    expect(safePath("/cases?q=a&page=2")).toBe("/cases?q=a&page=2");
  });

  it.each([
    null,
    "",
    "cases",
    "https://evil.example/cases",
    "//evil.example",
    "/\\evil.example",
    "/\t/evil.example",
    "/.//evil.example",
    "javascript:alert(1)",
    "/login?next=/cases",
  ])("sends %j to the case list", (target) => {
    expect(safePath(target)).toBe("/cases");
  });
});

describe("list address", () => {
  it("survives a round trip", () => {
    const address = "q=ramesh&status=NEW&status=INVESTIGATING&sort=reference&order=asc&page=2";
    expect(writeListParams(readListParams(new URLSearchParams(address))).toString()).toBe(address);
  });

  it("ignores values the API would refuse", () => {
    const params = readListParams(
      new URLSearchParams("status=LOST&status=toString&sort=amount&order=up&page=-1"),
    );
    expect(writeListParams(params).toString()).toBe("");
  });

  it("goes back to page 1 on any other change", () => {
    const params = readListParams(new URLSearchParams("q=a&page=3"));
    expect(changeListParams(params, { status: ["NEW"] }).page).toBe(1);
    expect(changeListParams(params, { page: 2 })).toMatchObject({ q: "a", page: 2 });
  });
});
