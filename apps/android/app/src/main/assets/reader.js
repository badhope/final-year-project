"use strict";
for (const formula of document.querySelectorAll(".formula")) {
    if (typeof katex !== "undefined") {
        katex.render(formula.textContent, formula, {
            displayMode: formula.classList.contains("display"),
            throwOnError: false,
            trust: false,
            maxExpand: 500,
            output: "htmlAndMathml"
        });
    }
}
