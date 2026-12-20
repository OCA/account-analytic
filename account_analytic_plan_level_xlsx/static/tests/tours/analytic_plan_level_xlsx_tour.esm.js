import {registry} from "@web/core/registry";

registry.category("web_tour.tours").add("analytic_plan_level_xlsx_tour", {
    steps: () => [
        {
            content: "Wait for the plan rows of the pivot",
            trigger: ".o_pivot tr.o_analytic_plan_level_1",
        },
        {
            content: "Export to a spreadsheet",
            trigger: ".o_pivot_download",
            run: "click",
        },
        {
            content: "The export did not fail",
            trigger: "body:not(:has(.o_error_dialog))",
        },
    ],
});
