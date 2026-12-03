import { useRouterState } from '@tanstack/react-router'

/**
 * True while the very first visit is to the home page and its code is still on the way.
 *
 * The header waits with it. A sign-in link shown earlier could be pressed while that code loads;
 * Firefox and Safari then cancel the load, and the router answers a failed module by reloading the
 * home page, which takes the reader back from the sign-in page they asked for.
 */
export function useHomeOpening(): boolean {
  return useRouterState({ select: (state) => state.location.pathname === '/' && !state.resolvedLocation })
}
