/** The title split where the author paused, so lines break there first. Joining the parts gives the title back. */
export function titlePhrases(title: string): string[] {
  return title.match(/（[^）]*）?|[^：，？！—（]+[：，？！—]*|[：，？！—]+/gu) ?? [title]
}
