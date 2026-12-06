"""Minimal status entry point, intentionally without policy calculations."""

from bdpl.status import ProjectStatus


def main() -> None:
    print(ProjectStatus().model_dump_json(indent=2))


if __name__ == "__main__":
    main()
