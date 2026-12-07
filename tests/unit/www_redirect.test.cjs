const assert = require("node:assert/strict");
const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");
const { after, test } = require("node:test");

// Match the two files Terraform packages for Lambda@Edge.
const bundle = fs.mkdtempSync(path.join(os.tmpdir(), "knownfood-www-"));
after(() => fs.rmSync(bundle, { recursive: true }));
fs.copyFileSync(
  path.join(__dirname, "../../infra/terraform/modules/web/www_redirect.js"),
  path.join(bundle, "index.js"),
);
fs.writeFileSync(path.join(bundle, "domain.json"), JSON.stringify("knownfood.org"));
const { handler } = require(path.join(bundle, "index.js"));

function invoke(request) {
  return handler({ Records: [{ cf: { request } }] });
}

for (const [host, uri, querystring, method] of [
  ["www.knownfood.org", "/", "", "GET"],
  ["WWW.KNOWNFOOD.ORG:443", "/p/a%2Fb/", "a=1&b=2&a=3&flag&empty=", "HEAD"],
  ["www.knownfood.org", "/_next/static/chunks/a.js", "v=a+b%20c%26d%3D", "GET"],
  ["www.knownfood.org", "/api/catalog/resolve/batch", "q=%2F", "POST"],
  ["www.knownfood.org", "//example.org/path", "", "GET"],
]) {
  test(`redirects ${method} ${uri} with its original query`, async () => {
    const result = await invoke({ headers: { host: [{ value: host }] }, uri, querystring, method });
    assert.equal(result.status, "308");
    const suffix = querystring ? `?${querystring}` : "";
    assert.equal(result.headers.location[0].value, `https://knownfood.org${uri}${suffix}`);
  });
}

for (const host of ["knownfood.org", "staging.knownfood.org", "example.cloudfront.net"]) {
  test(`passes through ${host}`, async () => {
    const request = { headers: { host: [{ value: host }] }, uri: "/", querystring: "q=milk" };
    assert.strictEqual(await invoke(request), request);
  });
}

test("migration bundle redirects the old apex and both www hosts directly", async () => {
  const next = path.join(bundle, "migration");
  fs.mkdirSync(next);
  fs.copyFileSync(path.join(bundle, "index.js"), path.join(next, "index.js"));
  fs.writeFileSync(path.join(next, "domain.json"), JSON.stringify("knowingfood.org"));
  const migrated = require(path.join(next, "index.js")).handler;
  for (const host of ["knownfood.org", "www.knownfood.org", "www.knowingfood.org", "knowingfood.org", "api.knownfood.org"]) {
    const request = { headers: { host: [{ value: host }] }, uri: "/product/a%2Fb", querystring: "q=x&q=y&flag" };
    const result = await migrated({ Records: [{ cf: { request } }] });
    if (host === "knowingfood.org" || host === "api.knownfood.org") {
      assert.strictEqual(result, request);
    } else {
      assert.equal(result.status, "308");
      assert.equal(result.headers.location[0].value, "https://knowingfood.org/product/a%2Fb?q=x&q=y&flag");
    }
  }
});

test("commercial vanity hosts retain encoded paths, bare keys and repeated parameters", async () => {
  const next = path.join(bundle, "commercial");
  fs.mkdirSync(next);
  fs.copyFileSync(path.join(bundle, "index.js"), path.join(next, "index.js"));
  const paths = { "knownfood.org": "", "knowing.recipes": "/recipes", "knowing.cooking": "/kitchens" };
  fs.writeFileSync(path.join(next, "domain.json"), JSON.stringify({ domain: "knowing.food", paths }));
  const { handler } = require(path.join(next, "index.js"));
  for (const [host, prefix] of Object.entries(paths)) {
    for (const uri of ["/", "/a%2Fb/"]) {
      const request = { headers: { host: [{ value: host }] }, uri, querystring: "x=1&x=2&flag" };
      const result = await handler({ Records: [{ cf: { request } }] });
      assert.equal(result.status, "308");
      const target = prefix && uri === "/" ? prefix : prefix + uri;
      assert.equal(result.headers.location[0].value, "https://knowing.food" + target + "?x=1&x=2&flag");
    }
  }
});
