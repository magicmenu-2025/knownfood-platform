"use strict";

const domain = require("./domain.json");

exports.handler = async (event) => {
  const request = event.Records[0].cf.request;
  const host = request.headers.host[0].value.toLowerCase().replace(/:(80|443)$/, "");
  if (host !== `www.${domain}`) return request;

  const query = request.querystring ? `?${request.querystring}` : "";
  return {
    status: "308",
    statusDescription: "Permanent Redirect",
    headers: {
      location: [{ key: "Location", value: `https://${domain}${request.uri}${query}` }],
    },
  };
};
