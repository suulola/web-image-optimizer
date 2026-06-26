"""Code generation functionality."""

from web_image_optimizer.codegen.generator import generate_code
from web_image_optimizer.codegen.packaging import PackageResult, package_manifest

__all__ = ["PackageResult", "generate_code", "package_manifest"]
