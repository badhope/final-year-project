import { createFileRoute, redirect } from '@tanstack/react-router'

// This address is still present in delivered review emails and saved links.
export const Route = createFileRoute('/review/assignments')({
  beforeLoad: ({ location }) => {
    throw redirect({
      to: '/review',
      search: { ...location.search, tab: 'assignments' },
      hash: location.hash,
      replace: true,
    })
  },
})
