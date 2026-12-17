"""Regression checks for the pinned Move Furniture source audit."""
import unittest

from check import MOVE_SITES, move_hooks


def fixture():
    declarations, enable, disable = [], [], []
    callbacks = ['MoveFurniturePatch'] * 5 + ['LightSwitchPatch'] * 2 + ['PATCH_MoveFurnButton']
    for i, (name, callback) in enumerate(zip(MOVE_SITES, callbacks)):
        declarations.append(f'static Address {name}(0x{i});')
        enable.append(f'h{i}.Initialize({name}.addr, (u32){callback}); h{i}.Enable();')
        disable.append(f'h{i}.Disable();')
    return '\n'.join(['void roomSeeder(MenuEntry *entry) {', *declarations,
                      'if(entry->WasJustActivated()) {', *enable,
                      '} else if(!entry->IsActivated()) {', *disable, '}}'])


class MoveFurnitureTests(unittest.TestCase):
    def test_complete(self):
        self.assertEqual(len(move_hooks(fixture())), 8)

    def test_missing_rollback(self):
        with self.assertRaises(ValueError):
            move_hooks(fixture().replace('h7.Disable();', ''))

    def test_incorrect_callback(self):
        with self.assertRaises(ValueError):
            move_hooks(fixture().replace('LightSwitchPatch', 'MoveFurniturePatch', 1))

    def test_duplicate_target(self):
        with self.assertRaises(ValueError):
            move_hooks(fixture().replace('placingFurniture1.addr', 'placingFurniture2.addr'))
