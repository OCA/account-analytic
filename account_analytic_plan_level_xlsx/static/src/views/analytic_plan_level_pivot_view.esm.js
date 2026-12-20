import {
    AnalyticPlanLevelPivotModel,
    AnalyticPlanLevelPivotRenderer,
} from "@account_analytic_plan_level/views/analytic_plan_level_pivot_view.esm";
import {download} from "@web/core/network/download";
import {patch} from "@web/core/utils/patch";

export const EXPORT_URL = "/account_analytic_plan_level_xlsx/pivot/export_xlsx";

patch(AnalyticPlanLevelPivotModel.prototype, {
    /**
     * The exported rows also carry the depth of the plan level rows, to shade
     * them in the spreadsheet as on the screen.
     */
    exportData() {
        const data = super.exportData();
        const rows = this.getTable().rows;
        data.rows.forEach((row, index) => {
            row.analytic_level = rows[index].analyticPlanLevel || 0;
        });
        return data;
    },
});

patch(AnalyticPlanLevelPivotRenderer.prototype, {
    /**
     * Export with the context of the table (domain, search facets and search
     * panel selection) and the plan level of every row, to a route that
     * writes it with the colors of the screen.
     */
    onDownloadButtonClicked() {
        if (this.model.getTableWidth() > 16384) {
            return super.onDownloadButtonClicked();
        }
        const table = this.model.exportData();
        table.export_info = this.getExportInfo();
        return download({
            url: EXPORT_URL,
            data: {
                data: new Blob([JSON.stringify(table)], {type: "application/json"}),
            },
        });
    },

    getExportInfo() {
        const searchModel = this.env.searchModel;
        const fieldOf = (groupId) =>
            searchModel.getSearchItems((item) => item.groupId === groupId)[0]
                ?.fieldName;
        return {
            // Whole domain of the table, to tell what it covers (period...)
            domain: this.model.searchParams.domain,
            facets: searchModel.facets
                .filter((facet) => facet.type === "field")
                .map((facet) => ({
                    field: fieldOf(facet.groupId),
                    values: facet.values,
                })),
            panel: searchModel
                .getSections((section) => section.type === "category")
                .filter((section) => section.activeValueId)
                .map((section) => ({
                    field: section.fieldName,
                    id: section.activeValueId,
                    name: section.values.get(section.activeValueId)?.display_name || "",
                })),
        };
    },
});
