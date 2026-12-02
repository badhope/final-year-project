export function isQuietRoute(path: string) {
  return path === '/' || path === '/search' || path === '/catalog' || path.startsWith('/catalog/')
}
