"""Review of U3: photo_turns() in the backend asks once, with each path once (sorted), keeps only the turned answers for
paths it asked for, and fails soft. No network: a fake Rest."""
import asyncio

from app.db import DbError
from app.photos import photo_turns


class Rest:
    def __init__(self, answer):
        self.answer = answer
        self.calls = []

    async def rpc(self, fn, args):
        self.calls.append((fn, args))
        if isinstance(self.answer, Exception):
            raise self.answer
        return self.answer


def test_each_path_is_asked_once_and_only_asked_paths_come_back():
    db = Rest([{'storage_path': 'u/a.jpg', 'turn': 90}, {'storage_path': 'u/b.jpg', 'turn': 270},
               {'storage_path': 'u/not-asked.jpg', 'turn': 180}, {'storage_path': 'u/a.jpg', 'turn': 45}])
    got = asyncio.run(photo_turns(db, ['u/b.jpg', None, 'u/a.jpg', 'u/b.jpg', '']))
    assert db.calls == [('photo_turns', {'p_paths': ['u/a.jpg', 'u/b.jpg']})]
    assert got == {'u/a.jpg': 90, 'u/b.jpg': 270}


def test_no_paths_ask_nothing_and_a_failure_is_unturned():
    db = Rest([])
    assert asyncio.run(photo_turns(db, [None, ''])) == {} and db.calls == []
    assert asyncio.run(photo_turns(Rest(DbError(500, {'message': 'down'})), ['u/a.jpg'])) == {}
    many = [f'u/{i}.jpg' for i in range(2000)]   # a big collection: one call, and a set to look each answer up in
    db = Rest([{'storage_path': p, 'turn': 90} for p in many])
    assert len(asyncio.run(photo_turns(db, many))) == 2000 and len(db.calls) == 1
