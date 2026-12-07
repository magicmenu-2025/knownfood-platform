"use strict";

const config = require("./domain.json");
const domain = typeof config === "string" ? config : config.domain;
const prefixes = config.paths || {};

// Activate the legacy website redirects only in a bundle built for the new domain.
const redirectHosts = new Set([`www.${domain}`, ...Object.keys(prefixes)]);
if (domain === "knowingfood.org") {
  redirectHosts.add("knownfood.org");
  redirectHosts.add("www.knownfood.org");
}

exports.handler = async (event) => {
  const request = event.Records[0].cf.request;
  const host = request.headers.host[0].value.toLowerCase().replace(/:(80|443)$/, "");
  if (!redirectHosts.has(host)) return request;

  const prefix = prefixes[host] || "";
  const path = prefix && request.uri === "/" ? prefix : prefix + request.uri;
  const query = request.querystring ? `?${request.querystring}` : "";
  return {
    status: "308",
    statusDescription: "Permanent Redirect",
    headers: {
      location: [{ key: "Location", value: `https://${domain}${path}${query}` }],
    },
  };
};
