# SPDX-License-Identifier: Apache-2.0
"""Starts Patina, on a Mac too. Patina asks for Vulkan only, but the library under it speaks the Mac's Metal as well; nothing in Patina itself is changed. Tried with 1.1.0: its 22 materials come out like the author's."""
import os, sys

os.environ.setdefault("PATINA_NO_UPDATE_CHECK", "1")
if sys.platform == "darwin":
    from wgpu.backends.wgpu_native.extras import set_instance_extras
    from patina.core import device
    set_instance_extras(backends=["Metal"]); device._instance_configured = True

from patina.cli import main
sys.exit(main())
