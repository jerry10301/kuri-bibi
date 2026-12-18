// Serves 栗比比 at https://skwicat.com/kuri-bibi by forwarding to its Cloud Run service,
// whose address is the ORIGIN secret (`npx wrangler secret put ORIGIN`), kept out of git.
// Cloud Run can map a whole host name to a service but not a path under one, so this
// Worker strips the /kuri-bibi prefix and passes the request through, streaming both ways
// (MCP over Streamable HTTP answers with server-sent events). /kuri-bibi itself is a page
// on how to add the connector.
import PAGE from "./page.html";
import XIAOLI from "../../src/kuri_bibi/mascot/mascot-happy.webp";

import S0 from "./shots/chatgpt-1-menu.webp";
import S1 from "./shots/chatgpt-2-form.webp";
import S2 from "./shots/chatgpt-3-connect.webp";
import S3 from "./shots/chatgpt-4-mention.webp";
import S4 from "./shots/chatgpt-5-ask.webp";
import S5 from "./shots/chatgpt-6-board.webp";
import S6 from "./shots/chatgpt-7-like.webp";
import S7 from "./shots/claude-2-url.webp";
import S8 from "./shots/claude-3-name.webp";
import S9 from "./shots/claude-4-added.webp";
import S10 from "./shots/claude-5-ask.webp";
import S11 from "./shots/claude-6-board.webp";
import S12 from "./shots/claude-7-like.webp";
const SHOTS = {"chatgpt-1-menu": S0, "chatgpt-2-form": S1, "chatgpt-3-connect": S2, "chatgpt-4-mention": S3, "chatgpt-5-ask": S4, "chatgpt-6-board": S5, "chatgpt-7-like": S6, "claude-2-url": S7, "claude-3-name": S8, "claude-4-added": S9, "claude-5-ask": S10, "claude-6-board": S11, "claude-7-like": S12};

const PREFIX = "/kuri-bibi";

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    const rest = url.pathname.slice(PREFIX.length);
    if (rest === "" || rest === "/") {
      return new Response(PAGE, {headers: {"content-type": "text/html; charset=utf-8", "cache-control": "public, max-age=300"}});
    }
    if (rest === "/xiaoli.webp") {
      return new Response(XIAOLI, {headers: {"content-type": "image/webp", "cache-control": "public, max-age=86400"}});
    }
    const shot = rest.match(/^\/shots\/([a-z0-9-]+)\.webp$/);
    if (shot && SHOTS[shot[1]]) {
      return new Response(SHOTS[shot[1]], {headers: {"content-type": "image/webp", "cache-control": "public, max-age=86400"}});
    }
    return fetch(new Request(env.ORIGIN + rest + url.search, request));
  },
};
