"""Late-bound filesystem dependencies for gamelist metadata parsing."""


def platform_handler():
    """Resolve platform storage after filesystem initialization completes."""
    from handler.filesystem import fs_platform_handler

    return fs_platform_handler


def resource_handler():
    """Resolve media resources without a metadata/filesystem import cycle."""
    from handler.filesystem import fs_resource_handler

    return fs_resource_handler
