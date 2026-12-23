import { expect, it, vi } from "vitest";
import nginx from "../nginx.conf?raw";
import cloudflare from "../public/_headers?raw";
import worker from "./index";

const env = { API_URL: "https://api.test", PROXY_KEY: "the-key" };

it("passes a request on with the key and the visitor's real address", async () => {
  const send = vi.spyOn(globalThis, "fetch").mockResolvedValue(new Response("{}", { status: 201 }));
  const response = await worker.fetch(
    new Request("https://refundry.test/api/v1/cases?a=1", {
      method: "POST",
      body: "{}",
      headers: {
        "CF-Connecting-IP": "203.0.113.7",
        "X-Visitor-Address": "198.51.100.1",
        "X-Proxy-Key": "a guess",
        "X-CSRF-Token": "kept",
      },
    }),
    env,
  );
  const onward = send.mock.calls[0]?.[0] as Request;
  send.mockRestore();
  expect(response.status).toBe(201);
  expect(response.headers.get("X-Content-Type-Options")).toBe("nosniff");
  expect(onward.url).toBe("https://api.test/api/v1/cases?a=1");
  expect(onward.method).toBe("POST");
  expect(await onward.text()).toBe("{}");
  expect(onward.headers.get("X-Visitor-Address")).toBe("203.0.113.7");
  expect(onward.headers.get("X-Proxy-Key")).toBe("the-key");
  expect(onward.headers.get("X-CSRF-Token")).toBe("kept");
});

it("has the same security headers on Cloudflare as in Docker", () => {
  const headers = [...nginx.matchAll(/add_header (\S+) "(.+)" always/g)];
  expect(headers).toHaveLength(3);
  for (const [, name, value] of headers) expect(cloudflare).toContain(`  ${name}: ${value}\n`);
});
