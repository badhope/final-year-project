var e=`(?:背景|目的|方法学补充|方法|主要拓展|结果|结论|本文的自我限制|局限)`;function t(t){return t.replace(/\r/g,``).replace(/\*\*/g,``).replace(RegExp(`\\n(?=${e}[。：])`,`g`),`\0`).replace(/\n{2,}/g,`\0`).replace(/(?<=[\u4e00-\u9fff])\n(?=[\u4e00-\u9fff])/g,``).replace(/\n/g,` `).replace(RegExp(`(?<=[。；])\\s*${e}[。：]`,`g`),e=>`\n\n${e.trim()}`).replace(/\u0000/g,`

`)}export{t};