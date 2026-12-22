# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).


def post_init_hook(env):
    """Recompute the work centre of the inspections of production orders (D2).

    A new dependency does not recompute stored values on its own."""
    Inspection = env["qc.inspection"]
    inspections = Inspection.with_context(active_test=False).search([("production_id", "!=", False)])
    env.add_to_compute(Inspection._fields["qms_workcenter_id"], inspections)
    inspections.flush_recordset(["qms_workcenter_id"])
