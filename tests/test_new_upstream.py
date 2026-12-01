#    test_new_upstream.py -- Tests for new_upstream.py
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
#

from breezy import errors
from breezy.tests import TestCase

try:
    from breezy.errors import PermissionDenied, UnexpectedHttpStatus
except ImportError:
    from dromedary.errors import PermissionDenied, UnexpectedHttpStatus

from ..new_upstream import (
    BranchOpenError,
    InvalidHttpResponse,
    UnsupportedProtocol,
    _convert_exception,
)

URL = "https://example.com/repo.git"


class ConvertExceptionTests(TestCase):
    def assertConverted(self, e):
        converted = _convert_exception(URL, e)
        self.assertIsInstance(converted, BranchOpenError)
        self.assertEqual((URL, str(e)), converted.args)

    def test_connection_error(self):
        e = errors.SocketConnectionError("example.com")
        converted = _convert_exception(URL, e)
        self.assertIsInstance(converted, BranchOpenError)
        self.assertEqual(URL, converted.args[0])
        self.assertEndsWith(converted.args[1], str(e))

    def test_http_errors(self):
        self.assertConverted(InvalidHttpResponse(URL, "bad"))
        self.assertConverted(UnexpectedHttpStatus(URL, 401))

    def test_too_many_requests(self):
        e = UnexpectedHttpStatus(URL, 429)
        raised = self.assertRaises(BranchOpenError, _convert_exception, URL, e)
        self.assertEqual((URL, str(e)), raised.args)

    def test_permission_denied(self):
        self.assertConverted(PermissionDenied(URL))

    def test_other_branch_open_errors(self):
        self.assertConverted(UnsupportedProtocol(URL, "no"))
        self.assertConverted(errors.TransportError("broken"))

    def test_not_branch(self):
        e = errors.NotBranchError(URL)
        converted = _convert_exception(URL, e)
        self.assertIsInstance(converted, BranchOpenError)
        self.assertEqual((URL, f"Branch does not exist: {e}"), converted.args)

    def test_socket_error(self):
        e = TimeoutError("timed out")
        converted = _convert_exception(URL, e)
        self.assertIsInstance(converted, BranchOpenError)
        self.assertEqual((URL, "Socket error: timed out"), converted.args)

    def test_unrelated(self):
        self.assertIs(None, _convert_exception(URL, ValueError("x")))
        self.assertIs(None, _convert_exception(URL, KeyError("x")))
