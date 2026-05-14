import json
from pathlib import Path

from fastapi.openapi.utils import get_openapi
from app.main import app


def export_for_platform(platform_name: str, path_keyword: str, output_path: Path) -> None:
    # 1. Filter routes: keep routes containing path_keyword or /common/
    filtered_routes = []
    for route in app.routes:
        if not hasattr(route, "path"):
            continue
        
        # We always include /common routes for both platforms, and specific routes for the given platform
        if path_keyword in route.path or "/common" in route.path:
            filtered_routes.append(route)

    # 2. Generate OpenAPI schema dynamically from filtered routes
    openapi_schema = get_openapi(
        title=f"EduPlay {platform_name.capitalize()} API",
        version="0.1.0",
        openapi_version=app.openapi_version,
        routes=filtered_routes,
    )

    # 3. Write to file
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(
        json.dumps(openapi_schema, ensure_ascii=False, indent=2), 
        encoding="utf-8"
    )
    print(f"✅ {platform_name} OpenAPI exported to {output_path}")


def main() -> None:
    # Resolve the repository root (4 levels up from this script: app/scripts -> app -> backend -> apps -> root)
    # Actually, the script is run with CWD=apps/backend in Taskfile, but it's safer to use absolute paths.
    repo_root = Path(__file__).resolve().parent.parent.parent.parent.parent
    contracts_dir = repo_root / "contracts"

    export_for_platform("admin", "/admin", contracts_dir / "openapi-admin.json")
    export_for_platform("mobile", "/mobile", contracts_dir / "openapi-mobile.json")


if __name__ == "__main__":
    main()
