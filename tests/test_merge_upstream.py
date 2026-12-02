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

import sys
import types
from unittest import mock

from debian.changelog import Changelog, Version

from ....tests import (
    TestCaseWithTransport,
)
from ....tests.features import ModuleAvailableFeature

from ..merge_upstream import (
    call_guess_upstream_metadata,
    changelog_add_new_version,
    get_upstream_branch_location,
)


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


class _Config:
    def __init__(self, upstream_branch=None):
        self.upstream_branch = upstream_branch


class GetUpstreamBranchLocationTests(TestCaseWithTransport):
    def setUp(self):
        super().setUp()
        # A module that is None in sys.modules cannot be imported, as if
        # it was not installed.
        patcher = mock.patch.dict(
            sys.modules,
            {
                "lintian_brush": None,
                "lintian_brush.vcs": None,
                "upstream_ontologist": None,
                "upstream_ontologist.guess": None,
            },
        )
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_configured(self):
        tree = self.make_branch_and_tree(".")
        self.assertEqual(
            ("https://example.com/foo.git", None),
            get_upstream_branch_location(
                tree, "", _Config("https://example.com/foo.git")
            ),
        )

    def test_configured_is_sanitized(self):
        tree = self.make_branch_and_tree(".")
        self.assertEqual(
            ("https://salsa.debian.org/jelmer/dulwich", None),
            get_upstream_branch_location(
                tree, "", _Config("git://salsa.debian.org/jelmer/dulwich")
            ),
        )

    def test_configured_keeps_credentials(self):
        tree = self.make_branch_and_tree(".")
        self.assertEqual(
            ("https://user:secret@github.com/jelmer/example", None),
            get_upstream_branch_location(
                tree, "", _Config("https://user:secret@github.com/jelmer/example")
            ),
        )

    def test_guessed_without_upstream_ontologist(self):
        tree = self.make_branch_and_tree(".")
        self.assertEqual(
            (None, None), get_upstream_branch_location(tree, "", _Config())
        )


UpstreamOntologistFeature = ModuleAvailableFeature("upstream_ontologist.guess")


class GetUpstreamBranchLocationGuessedTests(TestCaseWithTransport):
    def setUp(self):
        super().setUp()
        self.requireFeature(UpstreamOntologistFeature)

    def test_guessed_from_watch_file(self):
        tree = self.make_branch_and_tree(".")
        self.build_tree_contents(
            [
                ("debian/",),
                (
                    "debian/watch",
                    (
                        "version=4\n"
                        "https://github.com/breezy-team/breezy-debian/tags"
                        " .*/v?(\\d\\S*)\\.tar\\.gz\n"
                    ),
                ),
            ]
        )
        tree.add(["debian", "debian/watch"])
        self.assertEqual(
            (
                "https://github.com/breezy-team/breezy-debian.git",
                "https://github.com/breezy-team/breezy-debian",
            ),
            get_upstream_branch_location(tree, "", _Config()),
        )


# How PyO3 raises a panic in a Rust extension such as upstream-ontologist.
PanicException = type(
    "PanicException", (BaseException,), {"__module__": "pyo3_runtime"}
)


class CallGuessUpstreamMetadataTests(TestCaseWithTransport):
    def test_returns_the_guess(self):
        calls = []

        def guess(path, **kwargs):
            calls.append((path, kwargs))
            return {"Repository": "datum"}

        self.assertEqual(
            {"Repository": "datum"},
            call_guess_upstream_metadata(guess, "/src", True),
        )
        self.assertEqual(
            [
                (
                    "/src",
                    {
                        "trust_package": True,
                        "net_access": True,
                        "consult_external_directory": False,
                    },
                )
            ],
            calls,
        )

    def test_error_is_no_guess(self):
        def guess(path, **kwargs):
            raise RuntimeError("error sending request for url")

        self.assertEqual({}, call_guess_upstream_metadata(guess, "/src", False))

    def test_panic_is_no_guess(self):
        def guess(path, **kwargs):
            raise PanicException("failed to import exception")

        self.assertEqual({}, call_guess_upstream_metadata(guess, "/src", False))

    def test_other_error_propagates(self):
        def guess(path, **kwargs):
            raise TypeError("a bug")

        self.assertRaises(TypeError, call_guess_upstream_metadata, guess, "/src", False)

    def test_other_base_exception_propagates(self):
        def guess(path, **kwargs):
            raise KeyboardInterrupt()

        self.assertRaises(
            KeyboardInterrupt, call_guess_upstream_metadata, guess, "/src", False
        )


class GetUpstreamBranchLocationGuessFailsTests(TestCaseWithTransport):
    def setUp(self):
        super().setUp()

        def guess_upstream_metadata(path, **kwargs):
            raise PanicException("failed to import exception")

        patcher = mock.patch.dict(
            sys.modules,
            {
                "lintian_brush": None,
                "lintian_brush.vcs": None,
                "upstream_ontologist.guess": types.SimpleNamespace(
                    guess_upstream_metadata=guess_upstream_metadata
                ),
            },
        )
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_panic_means_unknown_upstream(self):
        tree = self.make_branch_and_tree(".")
        self.assertEqual(
            (None, None), get_upstream_branch_location(tree, "", _Config())
        )
