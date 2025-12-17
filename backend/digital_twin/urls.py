from django.urls import path, include
from .views import (
    home,
    redirect_to_admin,
    get_compounds,
    run_extraction,
    get_simulation_results,
    get_aggregated_results,
    get_sankey_diagram,
    get_extraction_performance,
    get_process_flow_diagram,
    get_compound_thermodynamics,
    get_operating_parameters,
    get_heatmap,
    test_endpoint
)

urlpatterns = [
    path('', home, name='home'),
    path('admin/', redirect_to_admin, name='admin'),
    
    # Data retrieval endpoints
    path('compounds/', get_compounds, name='get_compounds'),
    
    # Simulation endpoints
    path('run-extraction/', run_extraction, name='run_extraction'),
    path('simulation-results/<int:run_id>/', get_simulation_results, name='get_simulation_results'),
    
    # Visualization endpoints
    path('visualization/', include([
        path('sankey/<int:run_id>/', get_sankey_diagram, name='get_sankey_diagram'),
        path('performance/<int:run_id>/', get_extraction_performance, name='get_extraction_performance'),
        path('process-flow/<int:run_id>/', get_process_flow_diagram, name='get_process_flow_diagram'),
        path('thermodynamics/<int:run_id>/', get_compound_thermodynamics, name='get_compound_thermodynamics'),
        path('parameters/<int:run_id>/', get_operating_parameters, name='get_operating_parameters'),
        path('heatmap/<int:run_id>/', get_heatmap, name='get_heatmap'),
    ])),
    
    # Aggregated results endpoint
    path('aggregated-results/<int:run_id>/', get_aggregated_results, name='get_aggregated_results'),
    path('test/', test_endpoint, name='test_endpoint'),
]

# Debug print
print("\nAPI URL patterns:")
for pattern in urlpatterns:
    print(f"  {pattern.pattern}") 