import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { api } from '@/lib/api'

export interface StarClaimStatus {
  status: 'none' | 'pending' | 'verified' | 'rejected'
  github_username: string | null
  reward_xp: number
  repo_url?: string
}

export function useGithubStarClaim(options?: { enabled?: boolean }) {
  return useQuery({
    queryKey: ['gamification', 'github-star'],
    queryFn: async () => (await api.get<StarClaimStatus>('/gamification/github/star')).data,
    staleTime: 30_000,
    enabled: options?.enabled ?? true,
  })
}

export function useClaimGithubStar() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: async (username: string) =>
      (
        await api.post<{
          status: string
          github_username: string
          reward_xp: number
          already_claimed: boolean
          balance_xp: number
        }>('/gamification/github/star', { username })
      ).data,
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: ['gamification'] })
      void qc.invalidateQueries({ queryKey: ['me'] })
    },
  })
}

export function useSetProfileLook() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: async (payload: { profile_frame?: string | null; custom_title?: string | null }) =>
      (await api.post('/gamification/profile/look', payload)).data as {
        profile_frame: string | null
        custom_title: string | null
        title_key: string
      },
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: ['gamification'] })
      void qc.invalidateQueries({ queryKey: ['me'] })
    },
  })
}
