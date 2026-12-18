This module lets you browse and group the analytic items by the hierarchy of
their analytic plans.

## Analytic Plan search panel

The Analytic Items search view gets a search panel with the analytic plan tree,
using the plan `parent_id`, so users navigate the plan structure instead of a
flat list, and an **Analytic Plan** group-by. Plans can be left out of the
panel and of the plan levels below with **Include in Plan Levels**, so that each
database decides which branches of the hierarchy are meaningful.

## Plan levels

Analytic lines get one group-by per hierarchy level of their analytic plan,
counted top-down from the root plan (Root, Level 1 ... Level 4). Unlike the
standard `Project (n)` group-bys, which count upwards from the plan of the
analytic account, a given level always means the same depth in the hierarchy,
so grouping by Root, then Level 1, then Level 2 unfolds the plan tree
consistently even when accounts sit at different depths.

The plan and the plan levels are stored on the analytic lines. On installation
they are filled in SQL.

## List and pivot views

In the Analytic Items list view, plan levels a branch does not reach are
skipped: when grouping by a plan level only yields the empty group and a deeper
grouping follows, the list groups by the next one instead of showing a chain of
empty groups. This only applies to the analytic items views (through their own
`js_class`); other views keep the standard behaviour.

The same skipping applies to the Analytic Items pivot view, which also unfolds
down through the empty levels when a branch is expanded by hand, and shades the
plan rows by depth so that the hierarchy reads at a glance.
