async function proxyFetch(userUrl) {
  const response = await fetch(userUrl);
  return response.text();
}

module.exports = { proxyFetch };
