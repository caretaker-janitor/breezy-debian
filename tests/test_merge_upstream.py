#    test_merge_upstream.py -- Testsuite for builddeb's upstream merging.
#    Copyright (C) 2007 James Westby <jw+debian@jameswestby.net>
#
#    This file is part of bzr-builddeb.
#
#    bzr-builddeb is free software; you can redistribute it and/or modify
#    it under the terms of the GNU General Public License as published by
#    the Free Software Foundation; either version 2 of the License, or
#    (at your option) any later version.
#
#    bzr-builddeb is distributed in the hope that it will be useful,
#    but WITHOUT ANY WARRANTY; without even the implied warranty of
#    MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
#    GNU General Public License for more details.
#
#    You should have received a copy of the GNU General Public License
#    along with bzr-builddeb; if not, write to the Free Software
#    Foundation, Inc., 51 Franklin St, Fifth Floor, Boston, MA  02110-1301  USA
#

from debian.changelog import Changelog, Version

from ....tests import (
    TestCaseWithTransport,
)
from ....tests.features import ModuleAvailableFeature

from ..merge_upstream import (
    changelog_add_new_version,
    guessed_upstream_value,
)

UpstreamOntologistFeature = ModuleAvailableFeature("upstream_ontologist.guess")


class ChangelogAddNewVersionTests(TestCaseWithTransport):
    def test_add_new(self):
        tree = self.make_branch_and_tree(".")
        tree.lock_write()
        self.addCleanup(tree.unlock)
        tree.mkdir("debian")
        changelog_add_new_version(tree, "", "1.0", "sid", None, "somepkg")
        # changelog_add_new_version will version the changelog if it was
        # created
        with open("debian/changelog", "rb") as f:
            cl = Changelog(f)
        self.assertEqual(cl._blocks[0].package, "somepkg")
        self.assertEqual(cl._blocks[0].distributions, "UNRELEASED")
        self.assertEqual(cl._blocks[0].version, Version("1.0-1"))
        self.assertEqual([], list(tree.filter_unversioned_files(["debian/changelog"])))


class GuessedUpstreamValueTests(TestCaseWithTransport):
    def setUp(self):
        super().setUp()
        self.requireFeature(UpstreamOntologistFeature)

    def test_value(self):
        from upstream_ontologist.guess import guess_upstream_metadata

        self.build_tree_contents(
            [
                ("debian/",),
                (
                    "debian/watch",
                    (
                        "version=4\n"
                        "opts=mode=git https://github.com/breezy-team/breezy-debian.git"
                        " refs/tags/(.*)\n"
                    ),
                ),
            ]
        )
        metadata = guess_upstream_metadata(
            self.test_dir, net_access=False, consult_external_directory=False
        )
        self.assertEqual(
            "https://github.com/breezy-team/breezy-debian.git",
            guessed_upstream_value(metadata, "Repository"),
        )
        self.assertIsNone(guessed_upstream_value(metadata, "Donation"))
