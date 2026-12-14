"""Historical regression scripts have top-level assertions: run separately."""
import os,pathlib,subprocess,sys
root=pathlib.Path(__file__).resolve().parents[1]
env=os.environ.copy()
for key in ('DATABASE_URL','DELATAM_DB_PATH','DELATAM_USER','DELATAM_PASSWORD','DELATAM_ORIGIN','RENDER_EXTERNAL_URL','DELATAM_HOST','PORT'):
    env.pop(key,None)
failed=[]
for p in sorted((root/'tests').glob('test_*.py')):
    print('\n==',p.name,'==',flush=True)
    if subprocess.run([sys.executable,str(p)],cwd=root,env=env).returncode:failed.append(p.name)
print('\nFallos:',failed,flush=True)
raise SystemExit(bool(failed))
