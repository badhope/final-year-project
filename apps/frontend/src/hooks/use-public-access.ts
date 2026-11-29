import { useAuth } from '@/hooks/use-auth'
import { useCapabilities } from '@/hooks/use-capabilities'
import { readAccessRegion } from '@/lib/access'

/**
 * Whether the current visitor may read the public side of the site.
 *
 * The server capability is the source of truth. Overseas visitors keep the
 * long-standing read-only exception when the wall is on; the region cookie is
 * set by the backend and never grants write access on its own.
 */
export function usePublicReadAccess() {
  const auth = useAuth()
  const capabilities = useCapabilities()
  const overseas = readAccessRegion() === 'overseas'
  const wallEnabled = capabilities.data?.auth_wall_enabled
  const canRead =
    auth.isAuthenticated || wallEnabled === false || (wallEnabled === true && overseas)

  return {
    ...auth,
    capabilities,
    canRead,
    wallKnown: wallEnabled !== undefined,
  }
}
