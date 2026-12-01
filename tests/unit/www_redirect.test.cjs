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
