const BACKEND_ORIGIN = "https://startfind.onrender.com";

const API_PREFIXES = [
  "/auth",
  "/me",
  "/skills",
  "/directions",
  "/projects",
  "/catalog",
  "/roles",
  "/applications",
  "/health",
];

function isApiPath(pathname) {
  return API_PREFIXES.some(
    (prefix) => pathname === prefix || pathname.startsWith(`${prefix}/`)
  );
}

export default {
  async fetch(request, env) {
    const url = new URL(request.url);

    if (isApiPath(url.pathname)) {
      const backendUrl = new URL(`${url.pathname}${url.search}`, BACKEND_ORIGIN);
      return fetch(new Request(backendUrl, request));
    }

    return env.ASSETS.fetch(request);
  },
};
