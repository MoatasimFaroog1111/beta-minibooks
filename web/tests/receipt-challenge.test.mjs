import assert from "node:assert/strict";
import { test } from "node:test";
import { DECISIONS, readRef, shareMessage, elapsedSeconds, shouldCountReferral, acceptsCompletionEvent } from "../src/lib/receipt-challenge.mjs";
test("two distinct stories have their own complete outcomes", () => {
  assert.deepEqual(Object.keys(DECISIONS), ["call", "go"]);
  assert.notEqual(DECISIONS.call.ending, DECISIONS.go.ending);
  assert.ok(Object.values(DECISIONS).every(scene => scene.ending.length > 40));
});
test("ambiguous, malformed and oversized referral values are ignored", () => {
  assert.equal(readRef("abc123abcdef0123"), "abc123abcdef0123");
  for(const bad of [null,"abc","..%2F","abc123abcdef012345","abc123ABCDEF0123",["abc123abcdef0123"]])
    assert.equal(readRef(bad),null);
});
test("share never reveals a choice or ending and publishes seconds only on opt-in", () => {
  const plain=shareMessage(null), timed=shareMessage(12);
  assert.ok(!plain.includes("12"));
  assert.ok(timed.includes("12"));
  assert.ok(!timed.includes("اتصل") && !timed.includes(DECISIONS.go.ending));
});
test("elapsed seconds are rounded up and never falsified above 20", () => {
  assert.equal(elapsedSeconds(1000,12001),12);
  assert.equal(elapsedSeconds(1000,27000),26);
  assert.equal(elapsedSeconds(1000,500),0);
});
test("only one valid share token may mark a referral; privacy preferences opt out", () => {
 assert.equal(shouldCountReferral(["abc123abcdef0123"], false), true);
 assert.equal(shouldCountReferral(["abc123abcdef0123"], true), false);
 assert.equal(shouldCountReferral(["abc123abcdef0123","abc123abcdef0123"], false), false);
 assert.equal(shouldCountReferral(["not-a-code"], false), false);
});
test("completion endpoint only accepts its own fixed same-origin bodyless event", () => {
 const good = new Request("https://example.test/ar/challenge/event", {method:"POST",headers:{origin:"https://example.test","sec-fetch-site":"same-origin","x-minibooks-event":"receipt-ref-complete-v1"}});
 assert.equal(acceptsCompletionEvent(good), true);
 for (const edits of [{origin:"https://other.test"},{"sec-fetch-site":"cross-site"},{"x-minibooks-event":"anything"},{dnt:"1"},{"sec-gpc":"1"},{"content-length":"999"}]) {
  const headers = new Headers(good.headers);
  for(const [k,v] of Object.entries(edits)) headers.set(k,v);
  assert.equal(acceptsCompletionEvent(new Request(good.url,{method:"POST",headers})),false);
 }
 assert.equal(acceptsCompletionEvent(new Request(good.url,{method:"POST",headers:good.headers,body:"private"})),false);
});