from __future__ import annotations

import db
from tests.test_notes import TempDbTest


class DesignSettingTest(TempDbTest):
    def test_new_account_uses_lines(self) -> None:
        self.assertEqual(db.get_settings(self.user_id)["design"], "lines")

    def test_boxes_is_saved(self) -> None:
        self.assertEqual(db.update_settings(self.user_id, {"design": "boxes"})["design"], "boxes")
        self.assertEqual(db.get_settings(self.user_id)["design"], "boxes")

    def test_unknown_design_falls_back_to_lines(self) -> None:
        db.update_settings(self.user_id, {"design": "boxes"})
        self.assertEqual(db.update_settings(self.user_id, {"design": "bubbles"})["design"], "lines")

    def test_other_changes_keep_the_design(self) -> None:
        db.update_settings(self.user_id, {"design": "boxes"})
        self.assertEqual(db.update_settings(self.user_id, {"theme": "nord"})["design"], "boxes")
