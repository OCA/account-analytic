/* global document, performance, setTimeout */
import {registry} from "@web/core/registry";

registry.category("web_tour.tours").add("analytic_dashboard_tour", {
    steps: () => [
        {
            content: "Open the analytic dashboard",
            trigger: ".o_dashboard_name:contains('Analytics')",
            run: "click",
        },
        {
            content: "The key figures and the monthly chart are rendered",
            trigger: ".o-figure",
            run() {
                // 4 key figures and the monthly chart
                const count = document.querySelectorAll(".o-figure").length;
                if (count !== 5) {
                    throw new Error(`Expected 5 figures, found ${count}`);
                }
            },
        },
        {
            content: "Wait for the dashboard to load its data",
            trigger: ".o-figure",
            async run() {
                // The figures show up before the data they display: wait until
                // no more server calls end for a while, so that the browser is
                // not closed while the dashboard is still loading.
                const calls = () =>
                    performance
                        .getEntriesByType("resource")
                        .filter((entry) => entry.name.includes("/web/dataset/call_kw"))
                        .length;
                let count = -1;
                for (let i = 0; i < 20 && calls() !== count; i++) {
                    count = calls();
                    await new Promise((resolve) => setTimeout(resolve, 500));
                }
            },
        },
    ],
});
