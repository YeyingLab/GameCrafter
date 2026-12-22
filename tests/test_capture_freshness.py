"""Screenshots count as current by file-system time, never by a separately rounded clock."""
import json,os,tempfile,time,unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from game_pipeline.camera_validation import run
from game_pipeline.core import StageError,file_clock


class CaptureFreshnessTests(unittest.TestCase):
    def test_file_written_after_the_reading_is_never_older(self):
        with tempfile.TemporaryDirectory() as tmp:
            for i in range(300):
                start=file_clock(tmp);shot=Path(tmp)/f'{i}.png';shot.write_bytes(b'current')
                self.assertGreaterEqual(shot.stat().st_mtime,start)
            self.assertEqual(len(list(Path(tmp).iterdir())),300)

    def test_only_views_from_this_run_are_collected_when_the_process_clock_runs_ahead(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);project=root/'Game/Game.uproject';out=root/'stage';out.mkdir()
            saved=project.parent/'Saved';shots=saved/'Screenshots';shots.mkdir(parents=True);project.write_text('{}')
            stale=shots/'stale.png';stale.write_bytes(b'stale');os.utime(stale,(time.time()-30,)*2)
            def execute(*args,**kwargs):
                (saved/'GameDemoCameraQA.json').write_text(json.dumps({'passed':False,'probe_space_validated':True,'probe_queries':1,'cases':[]}))
                for i in range(4):(shots/f'{i}.png').write_bytes(b'current')
            ctx=SimpleNamespace(directory=out,machine={'unreal_editor':'UE.exe'},
                inputs={'playtest':{'passed':True},'ue_assemble':{'project':str(project)}},run=execute)
            real=time.time
            with patch('time.time',lambda:real()+1),self.assertRaisesRegex(StageError,'incomplete or failed'):run(ctx,{})
            self.assertEqual([p.read_bytes() for p in sorted(out.glob('view_*.png'))],[b'current']*4)


if __name__=='__main__':unittest.main()
