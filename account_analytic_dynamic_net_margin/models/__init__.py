# Order matters: the stored computed fields of the analytic lines read the
# plan columns while the module is being installed.
from . import res_company
from . import res_config_settings
from . import account_analytic_plan
from . import account_analytic_account
from . import account_analytic_line
from . import account_analytic_full_cost_report
