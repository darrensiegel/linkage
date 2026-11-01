"""Backend dispatch; dataset formats are never interpreted here."""

from pathlib import Path

from fplink.errors import ResourceError


def enrollment_backend(name, config):
    from fplink.backends.deepprint import check
    from fplink.backends.deepprint_production import DeepPrintBackend
    from fplink.backends.nbis import NbisBackend
    from fplink.resources import ResourceStore, bootstrap

    request = config.model_copy(deep=True)
    request.backends = [name]
    request.resources.verify_sample = False
    result = bootstrap(request)
    if not result.successful:
        raise ResourceError(result.model_dump_json())
    record = ResourceStore(config.runtime.work_dir).cached(name)
    if not record:
        raise ResourceError("Backend bootstrap did not produce resources")
    if name == "nbis":
        return NbisBackend(Path(record["paths"]["bin"])), record
    if name == "deepprint":
        check(record)
        if config.deepprint is not None:
            record = {
                **record,
                "enrollment_recipe": config.deepprint.model_dump(mode="json"),
                "research_environment": ResourceStore(config.runtime.work_dir).cached(
                    "deepprint-research"
                ),
            }
        return DeepPrintBackend(record, config.runtime), record
    raise ResourceError("Unknown backend")


def validate_template(path, backend):
    if backend == "nbis":
        from fplink.backends.nbis import validate_xyt

        return validate_xyt(path)
    if backend == "deepprint":
        from fplink.backends.deepprint_scoring import validate_vector

        return validate_vector(path)
    raise ResourceError("Unknown template backend")


def analysis_backend(analysis):
    from fplink.artifacts import read_json

    return read_json(analysis / "request.json")["scientific"].get("backend", "nbis")
