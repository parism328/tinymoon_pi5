import csv,json,sys,time,platform,resource,subprocess,hashlib
from pathlib import Path
import torch,numpy as np
root=Path(__file__).resolve().parent
package=root/'lunarloc_pi_v2'
sys.path.insert(0,str(package))
import run_pi
torch.set_num_threads(4)
net,config=run_pi.load(package/'models/small/best.pt')
def hw(command):
 return subprocess.run(command,capture_output=True,text=True).stdout.strip()
metadata={'model':'LunarLoc v2 small','board':Path('/proc/device-tree/model').read_text().strip(chr(0)),'architecture':platform.machine(),'python':platform.python_version(),'torch':torch.__version__,'threads':torch.get_num_threads(),'timing_repeats_per_example':5,'temperature_before':hw(['vcgencmd','measure_temp']),'throttled_before':hw(['vcgencmd','get_throttled']),'checkpoint_sha256':hashlib.sha256((package/'models/small/best.pt').read_bytes()).hexdigest()}
rows=[]
for source in csv.DictReader(open(package/'examples/ground_truth.csv')):
 e,n,h,tm,tl=run_pi.predict(net,net.localize,config,package/'examples'/source['pano'],package/'examples'/source['map'],iters=5)
 ge,gn,gh=[float(source[k]) for k in ['east_m','north_m','heading_deg']]
 row={'example':int(source['example']),'pred_east_m':e,'pred_north_m':n,'pred_heading_deg':h,'gt_east_m':ge,'gt_north_m':gn,'gt_heading_deg':gh,'position_error_m':float(np.hypot(e-ge,n-gn)),'heading_error_deg':abs((h-gh+180)%360-180),'map_encode_ms':tm,'localize_ms':tl}
 rows.append(row)
 with (root/'results.csv').open('w') as f:
  writer=csv.DictWriter(f,fieldnames=list(row));writer.writeheader();writer.writerows(rows)
 print(json.dumps(row),flush=True)
metadata.update({'peak_process_rss_MiB':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,'temperature_after':hw(['vcgencmd','measure_temp']),'throttled_after':hw(['vcgencmd','get_throttled']),'rows':rows})
(root/'results.json').write_text(json.dumps(metadata,indent=2)+'\n')
print('BENCHMARK_COMPLETE',flush=True)
