#    test_cmds.py -- Tests for the helpers in cmds.py
#
#    This file is part of breezy-debian.
#
#    breezy-debian is free software; you can redistribute it and/or modify
#    it under the terms of the GNU General Public License as published by
#    the Free Software Foundation; either version 2 of the License, or
#    (at your option) any later version.
#
#    breezy-debian is distributed in the hope that it will be useful,
#    but WITHOUT ANY WARRANTY; without even the implied warranty of
#    MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
#    GNU General Public License for more details.
#
#    You should have received a copy of the GNU General Public License
#    along with breezy-debian; if not, write to the Free Software
#    Foundation, Inc., 51 Franklin St, Fifth Floor, Boston, MA  02110-1301  USA

from ..cmds import _get_distiller
from ..config import BUILD_TYPE_NATIVE
from ..source_distiller import DebcargoDistiller, NativeSourceDistiller
from ..util import debuild_config
from . import BuilddebTestCase


class GetDistillerTests(BuilddebTestCase):
    def get_distiller(self, package_name):
        self.package_name = package_name
        tree = self.make_branch_and_tree(".")
        self.build_tree(["debian/", "debian/debcargo.toml"])
        changelog = self.make_changelog()
        self.write_changelog(changelog, "debian/changelog")
        tree.add(["debian/", "debian/changelog", "debian/debcargo.toml"])
        return _get_distiller(
            tree,
            "",
            tree.branch,
            changelog=changelog,
            build_type=BUILD_TYPE_NATIVE,
            config=debuild_config(tree, ""),
        )

    def test_debcargo_rust_package(self):
        self.assertIsInstance(self.get_distiller("rust-foo"), DebcargoDistiller)

    def test_debcargo_toml_not_rust_package(self):
        self.assertIsInstance(self.get_distiller("foo"), NativeSourceDistiller)
