import type { ReactNode } from 'react'

/**
 * Site drawings, one per record.
 *
 * Every drawing lives in a 160 × 100 frame and stands on its bottom edge, so it
 * can be set on any rule of the page. Geometry is computed from the values the
 * author gives wherever there are values. `basis: 'values'` means the lengths,
 * areas or counts are to scale with numbers in the work, and `shows` says so when
 * the author calls them estimates or examples. `basis: 'idea'` shows a relation
 * only: its counts are the drawing's own, so `shows` never states them as findings.
 *
 * Fills: fig-a main form, fig-b second form, fig-c ink. fig-h hollow, fig-l
 * hairline, fig-d dashed hairline. Text is drawn only at large sizes.
 */
export interface DrawingProps { large: boolean; en: boolean }
export interface Drawing {
  basis: 'values' | 'idea'
  shows: { zh: string; en: string }
  draw: (props: DrawingProps) => ReactNode
}

const BASE = 100
const half = (cx: number, r: number) => `M${cx - r} ${BASE}A${r} ${r} 0 0 1 ${cx + r} ${BASE}Z`
/** A repeatable scatter: the same cell always drifts the same way. */
const drift = (n: number) => { const v = Math.sin(n * 127.1) * 43758.5453; return v - Math.floor(v) - 0.5 }
const round = (n: number) => Math.round(n * 100) / 100

function Label({ x, y, children, anchor = 'middle', num = false, size = 4.6, on }: {
  x: number; y: number; children: ReactNode; anchor?: 'start' | 'middle' | 'end'; num?: boolean; size?: number; on?: 'a' | 'b'
}) {
  return <text className={'fig-t' + (num ? ' fig-n' : '') + (on ? ' fig-on-' + on : '')} x={x} y={y} textAnchor={anchor} fontSize={size}>{children}</text>
}

function smoothArea(xs: number[], lower: number[], upper: number[]): string {
  const line = (ys: number[], reverse: boolean) => {
    const order = xs.map((x, i) => [x, BASE - ys[i]] as const)
    if (reverse) order.reverse()
    return order.map(([x, y], i) => {
      if (!i) return `${reverse ? 'L' : 'M'}${x} ${y}`
      const [px, py] = order[i - 1]
      const mid = (px + x) / 2
      return `C${mid} ${py} ${mid} ${y} ${x} ${y}`
    }).join('')
  }
  return line(upper, false) + line(lower, true) + 'Z'
}

// 0284 · E(t) = 3(t − 29) + 300; T(n) = 10 + 33(n − 1) + 20; one melee and two ranged minions per wave, all last-hit.
const WAVES = [[82, 64], [84, 64], [85, 66], [87, 67], [88, 69], [90, 70], [93, 72]]
  .map(([melee, ranged], i) => ({ at: 10 + 33 * i + 20, value: melee + 2 * ranged }))
export const FARM = {
  waves: WAVES, natural: 933, neutral: 221,
  lane: WAVES.reduce((sum, wave) => sum + wave.value, 0), withTaiyi: 2884,
}
function farm({ large, en }: DrawingProps) {
  const x = (t: number) => round(2 + (t / 240) * 124)
  const y = (v: number) => round(BASE - (v / FARM.withTaiyi) * 93)
  const natural = (t: number) => (t < 30 ? 300 : 3 * (t - 29) + 300)
  let top = `M${x(0)} ${y(300)}L${x(30)} ${y(natural(30))}`
  let sum = 0
  for (const wave of WAVES) {
    top += `L${x(wave.at)} ${y(natural(wave.at) + sum)}`
    sum += wave.value
    top += `V${y(natural(wave.at) + sum)}`
  }
  top += `L${x(240)} ${y(natural(240) + sum)}`
  const floor = `L${x(240)} ${y(natural(240))}L${x(30)} ${y(natural(30))}L${x(0)} ${y(300)}Z`
  const ledger = [['fig-b', FARM.natural], ['fig-a', FARM.lane], ['fig-h', FARM.neutral]] as const
  let stacked = 0
  return <>
    <path className="fig-a" d={top + floor} />
    <path className="fig-b" d={`M${x(0)} ${BASE}V${y(300)}L${x(30)} ${y(natural(30))}L${x(240)} ${y(933)}V${BASE}Z`} />
    {ledger.map(([fill, value]) => {
      const from = y(stacked)
      stacked += value
      return <rect key={fill} className={fill} x={136} width={18} y={y(stacked)} height={round(from - y(stacked))} />
    })}
    <path className="fig-d" d={`M2 ${y(FARM.withTaiyi)}H154`} />
    {large && <>
      <Label x={2} y={y(FARM.withTaiyi) - 2} anchor="start" num>2,884</Label>
      <Label x={19} y={y(FARM.withTaiyi) - 2} anchor="start" size={4}>{en ? 'with Taiyi' : '与太乙真人同路'}</Label>
      <Label x={132} y={y(2707) + 4} anchor="end" num size={6.4}>2,707</Label>
      <Label x={122} y={96} anchor="end" on="b">{en ? 'Passive, 933' : '自然经济 933'}</Label>
      <Label x={122} y={59} anchor="end" on="a">{en ? 'Seven waves, 1,553' : '七波兵线 1,553'}</Label>
    </>}
  </>
}

// 0283 · solid = lower bound, hollow = what the upper bound adds. 127 + 25 = 152.
export const MICE = [
  { solid: 2, more: 0 }, { solid: 0, more: 10 }, { solid: 5, more: 5 }, { solid: 60, more: 0 }, { solid: 60, more: 10 },
]
function mice({ large, en }: DrawingProps) {
  const names = en ? ['BSc', 'MSc', 'Practice', 'Gene editing', 'Main experiment'] : ['本科', '硕士', '练手', '基因工程', '正式实验']
  const cell = 7.9
  let left = 1
  return <>{MICE.map((stage, s) => {
    const columns = Math.ceil((stage.solid + stage.more) / 10)
    const start = left
    left += columns * cell + cell * 0.9
    return <g key={s}>
      {Array.from({ length: stage.solid + stage.more }, (_, i) => <circle key={i} r={3.25}
        className={i < stage.solid ? 'fig-a' : 'fig-h'} cx={round(start + Math.floor(i / 10) * cell + cell / 2)} cy={round(BASE - (i % 10) * cell - 3.9)} />)}
      {large && s > 2 && <Label x={start + (columns * cell) / 2} y={14}>{names[s]}</Label>}
    </g>
  })}</>
}

// 0300 · facing west, north is to the right. The offset is shown larger than it is.
function sunset({ large, en }: DrawingProps) {
  return <>
    <path className="fig-d" d={`M58 ${BASE}V14`} />
    <path className="fig-h fig-dash" d={half(58, 42).slice(0, -1)} />
    <path className="fig-a fig-slide" d={half(84, 42)} />
    {large && <>
      <Label x={58} y={10}>{en ? 'Due west' : '正西'}</Label>
      <Label x={92} y={50}>{en ? 'Where it set' : '实拍的落日'}</Label>
      <Label x={156} y={96} anchor="end">{en ? 'North →' : '北 →'}</Label>
    </>}
  </>
}

// 0329 · flame height is proportional to the length of the streak.
function flame(cx: number, h: number): string {
  const p = (x: number, y: number) => `${round(cx + x * h)} ${round(BASE - y * h)}`
  return `M${p(-0.03, 1)}C${p(0.08, 0.76)} ${p(0.31, 0.6)} ${p(0.31, 0.3)}C${p(0.31, 0.1)} ${p(0.17, 0)} ${p(0, 0)}`
    + `C${p(-0.17, 0)} ${p(-0.31, 0.1)} ${p(-0.31, 0.3)}C${p(-0.31, 0.47)} ${p(-0.18, 0.53)} ${p(-0.15, 0.7)}C${p(-0.13, 0.82)} ${p(-0.1, 0.92)} ${p(-0.03, 1)}Z`
}
function streak({ large, en }: DrawingProps) {
  const k = 0.45
  return <>
    <path className="fig-a" d={flame(6, 5 * k)} />
    <path className="fig-a" d={flame(32, 60 * k)} />
    <path className="fig-a" d={flame(84, 200 * k)} />
    <path className="fig-b" d={flame(85, 88 * k)} />
    <text className="fig-t fig-n" x={142} y={BASE - 1.5} textAnchor="middle" fontSize={17}>0</text>
    {large && <>
      <Label x={0} y={92} anchor="start">{en ? 'Day 5' : '第 5 天'}</Label>
      <Label x={32} y={67}>{en ? 'Day 60' : '第 60 天'}</Label>
      <Label x={116} y={42}>{en ? 'Day 200' : '第 200 天'}</Label>
      <Label x={142} y={81}>{en ? 'One missed midnight' : '忘了一个零点'}</Label>
    </>}
  </>
}

// 0328 · the four periods and their order of strength follow table 1, which the author calls subjective.
function price({ large, en }: DrawingProps) {
  const xs = [0, 52, 96, 160]
  const rite = [30, 20, 1, 4]
  const repay = [38, 40, 7, 20]
  const cost = [41, 54, 13, large ? 230 : 100]
  return <>
    <path className="fig-a" d={smoothArea(xs, repay, cost)} />
    <path className="fig-b" d={smoothArea(xs, rite, repay)} />
    <path className="fig-a" opacity={0.3} d={smoothArea(xs, [0, 0, 0, 0], rite)} />
    {large && <>
      <Label x={6} y={88} anchor="start">{en ? 'Rite' : '礼'}</Label>
      <Label x={6} y={68} anchor="start" on="b">{en ? 'Repayment' : '偿'}</Label>
      <Label x={154} y={56} anchor="end" on="a">{en ? 'Price' : '价'}</Label>
      <path className="fig-l" d="M92 55V82" />
      <Label x={92} y={51}>{en ? '1950s to 70s' : '1950 至 70 年代'}</Label>
    </>}
  </>
}

// 0326 · §3.1 and §3.2: in a bigger place the droplets merge again, a bigger view disperses them.
// How many droplets there are is the drawing's choice; both sides have the same total area.
function dilute({ large, en }: DrawingProps) {
  const r = 14
  const small = round(r / Math.sqrt(24))
  return <>
    <path className="fig-l" d={`M3 ${BASE}V6H101V${BASE}`} />
    <circle className="fig-a" cx={52} cy={BASE - r} r={r} />
    <path className="fig-l" d={`M113 ${BASE}V59H157V${BASE}`} />
    {Array.from({ length: 24 }, (_, i) => <circle key={i} className="fig-a" r={small} cx={round(117.6 + (i % 6) * 7)} cy={round(BASE - 5.6 - Math.floor(i / 6) * 9.4)} />)}
    {large && <>
      <Label x={52} y={18}>{en ? 'A bigger world' : '更大的世界'}</Label>
      <Label x={135} y={52}>{en ? 'A bigger view' : '更大的世界观'}</Label>
    </>}
  </>
}

function everything({ large, en }: DrawingProps) {
  return <>
    {Array.from({ length: 13 }, (_, i) => <g key={i}>
      <path className="fig-l" d={`M${round(6 + i * 12.33)} 7L80 88`} />
      <circle className="fig-c" cx={round(6 + i * 12.33)} cy={7} r={2} />
    </g>)}
    <circle className="fig-a" cx={80} cy={86} r={14} />
    {large && <Label x={100} y={96} anchor="start">{en ? 'One explanation' : '同一个解释'}</Label>}
  </>
}

function entangled({ large, en }: DrawingProps) {
  return <>
    <path className="fig-a" d={half(60, 50)} />
    <path className="fig-b" d={half(100, 50)} />
    <path className="fig-k" d={`M50 ${BASE}A50 50 0 0 1 80 ${round(BASE - Math.sqrt(2500 - 400))}A50 50 0 0 1 110 ${BASE}Z`} />
    {large && <><Label x={26} y={44}>{en ? 'Parent' : '亲'}</Label><Label x={134} y={44}>{en ? 'Child' : '子'}</Label></>}
  </>
}

function dopamine({ large, en }: DrawingProps) {
  return <>
    {Array.from({ length: 11 }, (_, i) => {
      const x = 8 + i * 14.4
      return <path key={i} className={i === 10 ? 'fig-a' : 'fig-b'} d={`M${round(x - 5)} ${BASE}L${round(x)} ${round(80 - i * 7.2)}L${round(x + 5)} ${BASE}Z`} />
    })}
    <path className="fig-d" d="M2 80L158 2" />
    {large && <Label x={66} y={36} anchor="end">{en ? 'What it takes to feel it' : '不断抬升的刺激门槛'}</Label>}
  </>
}

// 0322 · conclusion 2: the safety minimum, "not lethal", treated as the highest standard. The six settings are the drawing's own.
function canteen({ large, en }: DrawingProps) {
  return <>
    <path className="fig-l" d={`M28 ${BASE}V4M132 ${BASE}V4${Array.from({ length: 6 }, (_, i) => `M24 ${8 + i * 15}H32M128 ${8 + i * 15}H136`).join('')}`} />
    <rect className="fig-a" x={16} width={128} y={90} height={5} />
    {large && <Label x={80} y={84} size={5}>{en ? 'The highest standard' : '最高标准'}</Label>}
  </>
}

function dissolved({ large, en }: DrawingProps) {
  const bars = [[4, 38, 0], [28, 54, 4], [54, 70, 19], [84, 58, 47]]
  return <>
    {bars.map(([x, h, turn]) => <rect key={x} className="fig-a" x={x} y={BASE - h} width={13} height={h} transform={`rotate(${turn} ${x + 13} ${BASE})`} />)}
    <rect className="fig-a" x={112} y={BASE - 13} width={46} height={13} />
    {large && <Label x={157} y={34} anchor="end">{en ? 'The data have dissolved' : '数据已就地解散'}</Label>}
  </>
}

function tooLong({ large, en }: DrawingProps) {
  const sheet = (x: number, h: number) => <g key={x}>
    <rect className="fig-a" x={x} y={BASE - h} width={30} height={h} />
    {Array.from({ length: Math.floor((h - 10) / 6) }, (_, i) => <rect key={i} className="fig-k" x={x + 5} y={BASE - 8 - i * 6} width={i % 4 === 3 ? 12 : 20} height={1.6} />)}
  </g>
  return <>
    {sheet(14, 22)}{sheet(62, 48)}{sheet(110, 130)}
    {large && <Label x={29} y={72}>{en ? 'What we asked for' : '本来要的'}</Label>}
  </>
}

// 0278 · P(t) = αA(t) − β∫|dA| + A0, run forward with α 1.5, β 0.44, A0 1.
const FELT = (() => {
  const given: number[] = []
  const felt: number[] = []
  let strain = 0
  for (let i = 0; i <= 80; i += 1) {
    const t = i / 80
    const a = 4.6 + 0.9 * Math.sin(t * 16)
    if (i) strain += Math.abs(a - given[i - 1])
    given.push(a)
    felt.push(1.5 * a - 0.44 * strain + 1)
  }
  return { given, felt }
})()
function attachment({ large, en }: DrawingProps) {
  const at = (v: number, i: number) => `${i * 2} ${round(BASE - v * 10.4)}`
  return <>
    <path className="fig-a" d={`M${FELT.given.map(at).join('L')}L160 ${BASE}L0 ${BASE}Z`} />
    <path className="fig-felt" d={`M${FELT.felt.map(at).join('L')}`} />
    {large && <>
      <Label x={154} y={64} anchor="end" on="a">{en ? 'Given, A(t)' : '付出 A(t)'}</Label>
      <Label x={34} y={14} anchor="start">{en ? 'Felt, P(t)' : '感知 P(t)'}</Label>
    </>}
  </>
}

// 0280 · the author's six steps; the sixth is "for reference only".
function despair({ large, en }: DrawingProps) {
  const steps = en ? ['Post', 'Message', 'Spam', 'Pay', 'Beg', 'See paper'] : ['发帖', '私聊', '刷屏', '利诱', '哀求', '仅供参考']
  return <>
    {steps.map((name, i) => <g key={name}>
      <rect className={i === 5 ? 'fig-h fig-dash' : 'fig-a'} x={3 + i * 26} width={25.2} y={BASE - (i + 1) * 15} height={(i + 1) * 15} />
      {large && <Label x={15.6 + i * 26} y={BASE - (i + 1) * 15 - 2.6} >{name}</Label>}
    </g>)}
    {!large && <circle className="fig-c" cx={119.5} cy={18.5} r={5.5} />}
  </>
}

function cells({ large, en }: DrawingProps) {
  const rows = []
  for (let c = 0; c < 15; c += 1) {
    for (let r = 0; r < 9; r += 1) {
      const n = c * 9 + r + 1
      const free = Math.max(0, (c - 5) / 9) ** 1.6
      const x = 4 + c * 9.6 + drift(n) * 22 * free
      const y = Math.min(BASE - 7.4, BASE - 7.4 - r * 9.6 + drift(n + 99) * 26 * free)
      rows.push(<rect key={n} className={free > 0.15 && drift(n + 7) < free * 0.5 - 0.42 ? 'fig-b' : 'fig-a'} x={round(x)} y={round(y)} width={7.4} height={7.4} rx={round(2 + free * 1.7)}
        transform={free > 0 ? `rotate(${round(drift(n + 31) * 120 * free)} ${round(x + 3.7)} ${round(y + 3.7)})` : undefined} />)
    }
  }
  return <>{rows}{large && <Label x={4} y={8} anchor="start">{en ? 'One body' : '一具身体'}</Label>}</>
}

function covered({ large, en }: DrawingProps) {
  return <>
    <path className="fig-a" d={`M50 ${BASE}V34A30 30 0 0 1 110 34V${BASE}Z`} />
    <rect className="fig-b" x={22} y={22} width={116} height={30} />
    {large && <Label x={80} y={39.8} size={8} on="b">{en ? 'A label' : '标签'}</Label>}
  </>
}

// 0288 · the manuscript compares eight works from the two countries. The published summary names four from each.
function eight({ large, en }: DrawingProps) {
  return <>
    {Array.from({ length: 8 }, (_, i) => {
      const a = Math.PI - (i * Math.PI) / 8 - 0.02
      const b = Math.PI - ((i + 1) * Math.PI) / 8 + 0.02
      const at = (r: number, t: number) => `${round(80 + r * Math.cos(t))} ${round(BASE - r * Math.sin(t))}`
      return <path key={i} className={i < 4 ? 'fig-a' : 'fig-b'} d={`M${at(27, a)}L${at(78, a)}A78 78 0 0 1 ${at(78, b)}L${at(27, b)}A27 27 0 0 0 ${at(27, a)}Z`} />
    })}
    <path className="fig-c" d={half(80, 20)} />
    {large && <><Label x={12} y={34}>{en ? 'Japan, 4' : '日本 4 部'}</Label><Label x={148} y={34}>{en ? 'China, 4' : '中国 4 部'}</Label></>}
  </>
}

// 0269 · one dot per typical case in the author's table 1.
function fieldwork({ large, en }: DrawingProps) {
  const cases = [[5, 2], [4, 3]]
  return <>
    <path className="fig-l" d={`M28 ${BASE}V4H132V${BASE}M80 4V${BASE}M28 52H132`} />
    {cases.flatMap((row, r) => row.map((count, c) => Array.from({ length: count }, (_, i) => <circle key={`${r}${c}${i}`}
      className={c ? 'fig-h' : 'fig-a'} r={5.6} cx={40 + c * 52 + (i % 3) * 14} cy={20 + r * 48 + Math.floor(i / 3) * 16} />)))}
    {large && <>
      <Label x={25} y={29} anchor="end">{en ? 'Foreseen' : '可预见'}</Label><Label x={25} y={77} anchor="end">{en ? 'Not' : '不可预见'}</Label>
      <Label x={135} y={29} anchor="start">{en ? 'No fix' : '不可解决'}</Label>
    </>}
  </>
}

// 0216 · example data in the paper, minutes to decide on dinner.
export const DINNER = [12.3, 23.6, 48.5, 31.2]
function dinner({ large, en }: DrawingProps) {
  const names = en ? ['BSc', 'MSc', 'PhD', 'Faculty'] : ['本科生', '硕士生', '博士生', '青年教师']
  return <>{DINNER.map((minutes, i) => {
    const h = round((minutes / 48.5) * 84)
    return <g key={minutes}>
      <rect className={i === 2 ? 'fig-a' : 'fig-b'} x={6 + i * 39} width={31} y={BASE - h} height={h} />
      {large && <><Label x={21.5 + i * 39} y={BASE - h - 8.4}>{names[i]}</Label><Label x={21.5 + i * 39} y={BASE - h - 2.6} num size={4.6}>{minutes}</Label></>}
    </g>
  })}</>
}

function hachimi({ large, en }: DrawingProps) {
  const star = Array.from({ length: 10 }, (_, i) => {
    const r = i % 2 ? 8.4 : 20
    const t = -Math.PI / 2 + (i * Math.PI) / 5
    return `${round(99 + r * Math.cos(t))} ${round(83.8 + r * Math.sin(t))}`
  }).join('L')
  const names = en ? ['Honey', 'Cat', 'Idol', 'Anything cute'] : ['蜂蜜', '猫', '偶像', '可爱标签']
  return <>
    <path className="fig-a" d={`M20 52C22 64 37 70 37 83A17 17 0 0 1 3 83C3 70 18 64 20 52Z`} />
    <path className="fig-a" d={`M42 ${BASE}V58L52 70H67L77 58V${BASE}Z`} />
    <path className="fig-a" d={`M${star}Z`} />
    <path className="fig-b" d={`M124 ${BASE}V68L140 56L156 68V${BASE}Z`} />
    <circle className="fig-k" cx={140} cy={68} r={2.6} />
    {large && names.map((name, i) => <Label key={name} x={[20, 59.5, 99, 140][i]} y={46}>{name}</Label>)}
  </>
}

// 0241 · successive updates in the delay app: +5, +15, +25, +55 minutes.
export const DELAYS = [55, 25, 15, 5]
function delay({ large }: DrawingProps) {
  const k = 156 / 55 / 2
  return <>{DELAYS.map((minutes, i) => <g key={minutes}>
    <path className={i % 2 ? 'fig-a' : 'fig-b'} d={half(round(2 + minutes * k), round(minutes * k))} />
    {large && <Label x={2 + minutes * k * 2 - minutes * k * 0.28 - 2} y={i === 3 ? 96 : 94} num anchor="end" size={i === 3 ? 3.4 : 5} on={i % 2 ? 'a' : 'b'}>{`+${minutes}`}</Label>}
  </g>)}</>
}

function rebuilt({ large, en }: DrawingProps) {
  return <>
    {Array.from({ length: 12 }, (_, i) => {
      const x = 3 + (i % 6) * 13 + drift(i + 3) * 7
      const y = BASE - 12 - (i > 5 ? 13 : 0) - Math.abs(drift(i + 13)) * 5
      return <rect key={i} className="fig-h" x={round(x)} y={round(y)} width={11} height={11} transform={`rotate(${round(drift(i + 41) * 70)} ${round(x + 5.5)} ${round(y + 5.5)})`} />
    })}
    {Array.from({ length: 12 }, (_, i) => <rect key={i} className="fig-a" x={104 + (i % 2) * 24} y={BASE - 14.4 - Math.floor(i / 2) * 15.4} width={22.6} height={14} />)}
    {large && <Label x={40} y={60}>{en ? 'The same pieces' : '同样的碎片'}</Label>}
  </>
}

export const DRAWINGS: Partial<Record<number, Drawing>> = {
  329: { basis: 'values', draw: streak, shows: { zh: '火苗的高度等于续了多少天：5、60、200，然后归零', en: 'Flame height equals days kept: 5, 60, 200, then zero' } },
  328: { basis: 'idea', draw: price, shows: { zh: '礼、偿、价的强弱，西周到 2026 年，按作者在表 1 的主观判断', en: 'How strong rite, repayment and price were, Western Zhou to 2026, after the author’s own judgement in table 1' } },
  327: { basis: 'idea', draw: everything, shows: { zh: '不管什么问题，都归到同一个解释', en: 'Whatever the question, the same explanation' } },
  326: { basis: 'idea', draw: dilute, shows: { zh: '同样多的痛苦：世界变大，它还是聚成一滴；世界观变大，它才散开', en: 'The same amount of pain: a bigger world leaves it in one drop, a bigger view disperses it' } },
  325: { basis: 'idea', draw: entangled, shows: { zh: '亲与子，重叠的那一块', en: 'Parent and child, and the part that overlaps' } },
  324: { basis: 'idea', draw: dopamine, shows: { zh: '每一次刺激都要比上一次更强', en: 'Each hit has to be stronger than the last' } },
  322: { basis: 'idea', draw: canteen, shows: { zh: '横杆放在最低一档：最低的安全底线，成了最高标准', en: 'The bar on its lowest setting: the minimum for safety has become the highest standard' } },
  301: { basis: 'idea', draw: cells, shows: { zh: '细胞从左到右，渐渐有了自己的主意', en: 'From left to right, the cells make up their own minds' } },
  300: { basis: 'idea', draw: sunset, shows: { zh: '课本上的落日在正西，实拍的落日偏北（偏移已放大）', en: 'The textbook sun sets due west, the photographed one further north (offset enlarged)' } },
  294: { basis: 'idea', draw: covered, shows: { zh: '一张标签，盖住了大半个人', en: 'A label that covers most of a person' } },
  289: { basis: 'idea', draw: dissolved, shows: { zh: '一组正在解散的柱形图', en: 'A bar chart in the process of dissolving' } },
  288: { basis: 'values', draw: eight, shows: { zh: '概要里点名的作品，日本四部、中国四部，同一个核心', en: 'The works named in the summary, four from Japan and four from China, with one core' } },
  287: { basis: 'idea', draw: tooLong, shows: { zh: '本来要的篇幅，和后来收到的篇幅', en: 'The length that was wanted, and the length that arrived' } },
  284: { basis: 'values', draw: farm, shows: { zh: '前四分钟的理论上限：自然经济 933，七波兵线 1,553，中立 221（作者给出 172 至 221）', en: 'The theoretical ceiling for the first four minutes: passive 933, seven waves 1,553, neutral 221 (the author gives 172 to 221)' } },
  283: { basis: 'values', draw: mice, shows: { zh: '作者的估算，一个圆是一只小鼠：实心是下限 127，空心是上限多出的 25', en: 'The author’s estimate, one circle for one mouse: 127 solid at the lower end, and the 25 more at the upper' } },
  280: { basis: 'idea', draw: despair, shows: { zh: '招募被试的六级绝望阶梯', en: 'The six steps of despair in recruiting participants' } },
  278: { basis: 'idea', draw: attachment, shows: { zh: '付出 A(t) 与感知 P(t)，按作者的公式示意', en: 'What is given, A(t), and what is felt, P(t), after the author’s formula' } },
  269: { basis: 'values', draw: fieldwork, shows: { zh: '可预见 × 可解决，一个圆是表 1 里的一类案例', en: 'Foreseeable by solvable, one circle for each case in table 1' } },
  241: { basis: 'values', draw: delay, shows: { zh: '文中设定的延误推送：+5、+15、+25、+55 分钟', en: 'Delay notices in the work’s invented scenario: +5, +15, +25, +55 minutes' } },
  216: { basis: 'values', draw: dinner, shows: { zh: '决定晚餐吃什么要几分钟（论文中的示例数据）', en: 'Minutes to choose dinner (example data in the paper)' } },
  115: { basis: 'idea', draw: hachimi, shows: { zh: '一个词换过的意思，按作者概要：蜂蜜、猫、偶像，最后是可爱标签', en: 'What one word has meant, after the author’s summary: honey, cat, idol, then anything cute' } },
  102: { basis: 'idea', draw: rebuilt, shows: { zh: '同样的碎片，散落，再重新垒起来', en: 'The same pieces, fallen and then rebuilt' } },
}
