import {AnalyticPivotRenderer} from "@analytic/views/pivot/pivot_renderer";
import {PLAN_LEVEL_FIELD_PREFIX} from "./analytic_plan_level_list_view.esm";
import {PivotModel} from "@web/views/pivot/pivot_model";
import {analyticPivotView} from "@analytic/views/pivot/pivot_view";
import {registry} from "@web/core/registry";

export class AnalyticPlanLevelPivotModel extends PivotModel {
    /**
     * Expanding a row by hand goes on through the plan levels its branch
     * does not reach, as the initial load already does.
     */
    async expandGroup(groupId, type) {
        await super.expandGroup(groupId, type);
        if (type !== "row") {
            return;
        }
        const tree = this._findGroup(this.data.rowGroupTree, groupId[0]);
        const [subTree] = tree.directSubTrees.values();
        if (
            tree.directSubTrees.size === 1 &&
            this._isEmptyPlanLevel(subTree.root.values) &&
            subTree.root.values.length < this.metaData.fullRowGroupBys.length
        ) {
            await this.expandGroup([subTree.root.values, []], type);
        }
    }

    /**
     * Skip the rows of the plan levels a branch does not reach: an empty
     * plan level group that is the only child of its parent is not shown and
     * its children are moved one level up. The plan level rows also get
     * their depth, to shade them.
     */
    _getTableRows(tree, columns) {
        const rows = super._getTableRows(tree, columns);
        if (tree !== this.data.rowGroupTree) {
            // Inner call of the recursion, the root call does the job
            return rows;
        }
        const nodes = [];
        const stack = [];
        for (const row of rows) {
            const node = {row, children: []};
            while (stack.length && stack.at(-1).row.indent >= row.indent) {
                stack.pop();
            }
            (stack.length ? stack.at(-1).children : nodes).push(node);
            stack.push(node);
        }
        const result = [];
        const emit = (node, siblings, shift) => {
            if (
                siblings.length === 1 &&
                node.children.length &&
                this._isEmptyPlanLevel(node.row.groupId[0])
            ) {
                for (const child of node.children) {
                    emit(child, node.children, shift + 1);
                }
                return;
            }
            const row = {...node.row, indent: node.row.indent - shift};
            if (this._isPlanLevelRow(row.groupId[0])) {
                row.analyticPlanLevel = row.indent;
            }
            result.push(row);
            for (const child of node.children) {
                emit(child, node.children, shift);
            }
        };
        for (const node of nodes) {
            emit(node, nodes, 0);
        }
        return result;
    }

    _isPlanLevelRow(rowValues) {
        if (!rowValues.length) {
            return false;
        }
        const groupBy = this.metaData.fullRowGroupBys[rowValues.length - 1];
        return groupBy.split(":")[0].startsWith(PLAN_LEVEL_FIELD_PREFIX);
    }

    _isEmptyPlanLevel(rowValues) {
        return this._isPlanLevelRow(rowValues) && rowValues.at(-1) === false;
    }
}

export class AnalyticPlanLevelPivotRenderer extends AnalyticPivotRenderer {
    // Adds a class with the depth of the plan level rows
    static template = "account_analytic_plan_level.PivotRenderer";
}

export const analyticPlanLevelPivotView = {
    ...analyticPivotView,
    Model: AnalyticPlanLevelPivotModel,
    Renderer: AnalyticPlanLevelPivotRenderer,
};

registry.category("views").add("analytic_plan_level_pivot", analyticPlanLevelPivotView);
