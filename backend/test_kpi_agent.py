from app.agents.kpi_agent import check_kpis

alerts = check_kpis("cloudcrm_inc")

print(alerts)