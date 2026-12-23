/** Runs on Cloudflare. Passes API requests to the server, so the app and its API share one address. */

export interface Env {
  /** Where the API runs, such as https://refundry-api.onrender.com */
  API_URL: string;
  /** The same value as the API's PROXY_KEY. */
  PROXY_KEY: string;
}

export default {
  async fetch(request: Request, env: Env): Promise<Response> {
    const { pathname, search } = new URL(request.url);
    const onward = new Request(new URL(pathname + search, env.API_URL), request);
    // Set, not added to, so a visitor cannot choose the address their limits are counted by.
    onward.headers.set("X-Visitor-Address", request.headers.get("CF-Connecting-IP") ?? "");
    onward.headers.set("X-Proxy-Key", env.PROXY_KEY);

    const reply = await fetch(onward, { redirect: "manual" });
    const response = new Response(reply.body, reply);
    response.headers.set("X-Content-Type-Options", "nosniff");
    return response;
  },
};
