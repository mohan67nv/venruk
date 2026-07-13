const API_KEY = "sk-live-abcdef1234567890";

function headers() {
  return { Authorization: `Bearer ${API_KEY}` };
}

module.exports = { headers };
