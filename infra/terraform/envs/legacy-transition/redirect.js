"use strict";

const retired = new Set(["librekitchen.org", "knownfood.org", "knowingfood.org"]
  .flatMap(host => [host, "www." + host]));

exports.handler = async event => {
  const request = event.Records[0].cf.request;
  if (!retired.has(request.headers.host?.[0]?.value.toLowerCase())) return request;
  const query = request.querystring ? "?" + request.querystring : "";
  return {
    status: "308",
    statusDescription: "Permanent Redirect",
    headers: {
      location: [{key: "Location", value: "https://knowing.food" + request.uri + query}],
      "cache-control": [{key: "Cache-Control", value: "public, max-age=300"}],
    },
  };
};
