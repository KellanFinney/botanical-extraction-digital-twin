from django.contrib import admin
from django.urls import path, include
from digital_twin.views import redirect_to_admin, get_compounds, run_extraction, get_simulation_results

urlpatterns = [
    path('', redirect_to_admin, name='redirect_to_admin'),
    path('admin/', admin.site.urls),
    path('api/digital-twin/', include('digital_twin.urls')),
    path('api/digital-twin/compounds/', get_compounds, name='get_compounds'),
    path('api/digital-twin/run-extraction/', run_extraction, name='run_extraction'),
    path('api/digital-twin/simulation-results/<int:run_id>/', get_simulation_results, name='get_simulation_results'),
]

# Debug print
print("\nMain URL patterns:")
for pattern in urlpatterns:
    print(f"  {pattern.pattern}")
