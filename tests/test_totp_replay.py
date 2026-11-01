from __future__ import annotations

import contextlib
import sqlite3
from unittest.mock import patch

import auth_security
import db
import main
from tests.test_notes import TempDbTest

NOW = 1_000_000_000
STEP = NOW // 30


class TotpReplayTest(TempDbTest):
    def setUp(self) -> None:
        super().setUp()
        self.secret = auth_security.generate_totp_secret()
        db.set_user_totp_secret(self.user_id, self.secret)
        db.enable_user_totp(self.user_id)
        clock = patch.object(auth_security.time, "time", return_value=NOW)
        clock.start()
        self.addCleanup(clock.stop)

    def check(self, step: int) -> str | None:
        return main.totp_error(self.user_id, self.secret, auth_security.totp_code(self.secret, step))

    def test_code_is_accepted_once(self) -> None:
        self.assertIsNone(self.check(STEP))
        self.assertEqual(self.check(STEP), "authenticator code already used, wait for the next one")

    def test_older_code_is_refused_after_a_newer_one(self) -> None:
        self.assertIsNone(self.check(STEP))
        self.assertIsNotNone(self.check(STEP - 1))
        self.assertIsNone(self.check(STEP + 1))

    def test_wrong_code_does_not_use_up_the_step(self) -> None:
        self.assertEqual(main.totp_error(self.user_id, self.secret, "000000"), "invalid authenticator code")
        self.assertIsNone(self.check(STEP))

    def test_new_secret_and_disable_reset_used_step(self) -> None:
        self.assertIsNone(self.check(STEP))
        self.secret = auth_security.generate_totp_secret()
        db.set_user_totp_secret(self.user_id, self.secret)
        self.assertIsNone(self.check(STEP))
        db.disable_user_totp(self.user_id)
        db.set_user_totp_secret(self.user_id, self.secret)
        self.assertIsNone(self.check(STEP))

    def test_used_step_is_per_user(self) -> None:
        other = db.create_user("other@example.com", "hash")
        self.assertTrue(db.claim_totp_step(self.user_id, STEP))
        self.assertTrue(db.claim_totp_step(int(other["id"]), STEP))

    def test_init_db_adds_column_to_existing_database(self) -> None:
        with contextlib.closing(sqlite3.connect(self.db_path)) as conn, conn:
            conn.execute("ALTER TABLE users DROP COLUMN totp_last_step")
        db.init_db()
        with contextlib.closing(sqlite3.connect(self.db_path)) as conn, conn:
            columns = {row[1] for row in conn.execute("PRAGMA table_info(users)")}
        self.assertIn("totp_last_step", columns)
