import csv,statistics as st, math,collections
from pathlib import Path
p=Path(__file__).resolve().parent
a=[{k:float(v) if k not in ['case','split','source'] else v for k,v in r.items()} for r in csv.DictReader(open(p/'GEOMETRY.csv')) if all(r.values())]
assert len(a)==len({x['case'] for x in a})==1000
def mean(k,z=a):return st.mean(x[k] for x in z)
print('size',len(a))
print('end_pp, inside_pp, eff, gap allowance, cap, blocked',mean('end_pp'),mean('inside_pp'),mean('effective_density'),st.mean(z['expanded_kit']*z['n']/90000-z['coverage'] for z in a),st.mean(z['cap']*z['w'] for z in a),sum(x['blocked'] for x in a))
for i in (10,20,25,33,50,67,75):
 k='tail'+str(i);r='req'+str(i)
 print(i,round(st.median(x[r] for x in a),3),sum(x[k]<1-1e-6 for x in a),[round(sum(x['w']*max(0,math.floor(x[k]-(100-t)*i/100/x['w']+1e-6)) for x in a)/1000+mean('coverage'),3) for t in [90,92,95,100]])
def gain(t,x):
 return max(0,math.floor((min(x['effective_density']+t,100))/x['w']+1e-8)-x['n'])
for t in (0,1,2,3,4,5,6,7,8):
 print(t,sum(gain(t,x)>0 for x in a),sum(gain(t,x)>=2 for x in a),sum(x['w']*gain(t,x) for x in a)/1000+mean('coverage'))
for t in (85,88,89):
 for j in range(1000):
  if sum(x['w']*gain(j/100,x) for x in a)/1000+mean('coverage')>=t:
   print(t,j/100);break
for l,h in [(0,11),(11,16),(16,21),(21,31),(31,1000)]:
 b=[x for x in a if l<=x['n']<h]
 print(l,len(b),[round(mean(k,b),3) for k in ['pieces','coverage','effective_density','end_pp','next','blocked','req50','concavity','largest_share']])
for key in ['pieces','concavity','largest_share','types']:
 b=sorted(a,key=lambda x:x[key])
 for w in [b[:250],b[-250:]]:
  print(key,round(w[0][key],4),round(w[-1][key],4),[round(mean(k,w),3) for k in ['n','coverage','effective_density','end_pp','next','blocked','req50','concavity','largest_share']])
for k in ['effective_density','next']:
 print(k, [sum(x[k]>=i for x in a) for i in [87,88,89,90,91,92]])
print('min tail empty',sum(x['end_pp']>=x['w'] for x in a))
print('tail exactly',round(st.mean((x['n']+math.floor(x['end_pp']/x['w']))*x['w'] for x in a),6))
print('blocked except',sum(x['w'] for x in a if not x['blocked'])/1000)
print('source',collections.Counter(x['source'] for x in a))
print('max',max(x['effective_density'] for x in a))

import matplotlib as mpl
mpl.use("Agg")
import matplotlib.pyplot as plt
ink='#122F4C';blue='#1362B1';teal='#087969';orange='#C04D12'
mpl.rcParams.update({'font.family':'DejaVu Sans','text.color':ink,'axes.labelcolor':ink,'xtick.color':ink,'ytick.color':ink,'axes.spines.top':False,'axes.spines.right':False,'axes.spines.left':False,'axes.edgecolor':'#b4c3d1','font.size':10})
fig,axs=plt.subplots(2,2,figsize=(13,8.8))
fig.subplots_adjust(left=.075,right=.97,bottom=.11,top=.81,hspace=.54,wspace=.24)
fig.text(.065,.945,'BOLT   /   Dư địa xếp thêm bộ trên 1.000 ca BTC',fontsize=20,weight='bold')
fig.text(.065,.902,'HYBRID V1   •   300 giây   •   3 CPU   •   seed 42      |      A–C đo trên bố cục đã lưu. D là kịch bản giả định.',fontsize=11)
def axset(ax,title,sub):
 ax.text(0,1.155,title,weight='bold',fontsize=12,transform=ax.transAxes)
 ax.text(0,1.045,sub,fontsize=9,transform=ax.transAxes)
 ax.grid(axis='y',color='#e4edf3');ax.set_axisbelow(True);ax.tick_params(length=0,pad=6)
ax=axs[0,0]
axset(ax,'A    Phần vải trống nằm ở đâu?','Tỉ lệ diện tích trống trong và ngoài dải đã xếp (%)')
grp=[[x for x in a if lo<=x['n']<hi] for lo,hi in [(0,11),(11,16),(16,21),(21,31),(31,1000)]]
for i,z in enumerate(grp):
 b=mean('inside_pp',z);e=mean('end_pp',z)
 ax.bar(i,b,color=blue,width=.64,label='Trong dải' if not i else None);ax.bar(i,e,bottom=b,color='#F8A452',width=.64,label='Hai đầu' if not i else None)
 ax.text(i,b*.5,f'{b:.2f}',ha='center',color='white',weight='bold');ax.text(i,b+e+.4,f'{e:.2f}',ha='center',color=orange,weight='bold')
ax.set_xticks(range(5),['≤10 bộ','11–15','16–20','21–30','≥31']);ax.set_ylim(0,24);ax.legend(frameon=False,ncol=2,loc='upper right',fontsize=9)
ax=axs[0,1]
axset(ax,'B    Nếu chỉ xếp lại đoạn cuối tấm','Số ca thiếu diện tích cho thêm 1 bộ, dù lấp kín đoạn này')
ps=[10,20,25,33,50,67,75];v=[sum(x['tail'+str(i)]<1-1e-6 for x in a) for i in ps]
ax.bar(range(7),v,width=.65,color=blue);ax.set_xticks(range(7),[str(i)+'%' for i in ps]);ax.set_ylim(0,1100)
for i,j in enumerate(v):ax.text(i,j+24,str(j),ha='center',weight='bold')
ax=axs[1,0]
axset(ax,'C    Để thêm một bộ, tấm phải phủ bao nhiêu?','Số ca theo độ phủ cần đạt sau khi thêm 1 bộ')
cuts=[0,86,88,90,92,94,200];v=[sum(l<x['next']<=r for x in a) for l,r in zip(cuts,cuts[1:])]
ax.bar(range(6),v,color=[teal,teal,blue,blue,orange,orange],width=.69)
ax.set_xticks(range(6),['≤86%','86–88','88–90','90–92','92–94','>94%']);ax.set_ylim(0,max(v)*1.18)
for i,j in enumerate(v):ax.text(i,j+5,str(j),ha='center',weight='bold')
ax=axs[1,1]
axset(ax,'D    Khi mật độ trong dải tăng đồng đều','Trục ngang là số điểm % tăng trong dải, trục dọc là độ phủ TB (%)')
ts=[i/100 for i in range(801)]
vs=[mean('coverage')+sum(x['w']*gain(t,x) for x in a)/1000 for t in ts]
ax.plot(ts,vs,color=teal,linewidth=2.6);ax.set_ylim(83,92);ax.set_xlim(0,8)
for y in [85,88,89]:
 t=next(t for t,v in zip(ts,vs) if v>=y)
 ax.hlines(y,0,t,color=orange,ls='--');ax.scatter([t],[y],s=32,color=orange,zorder=3)
 ax.text(t-.22,y+.19,f'{y}%  (+{t:.2f})'.replace('.',','),ha='right',fontsize=9,weight='bold')
fig.text(.065,.032,'D giả định tận dụng toàn chiều dài tấm ở mật độ mới, làm tròn xuống số bộ nguyên và giữ kết quả cũ nếu tốt hơn. Đây không phải điểm đã chạy.',fontsize=9)
for ax in axs.flat:
 for label in ax.texts:label.set_text(label.get_text().replace('.',','))
for ext in ['png','pdf']:fig.savefig(p/('BTC_FRONTIER.'+ext),dpi=175)
fig.savefig(p/'preview.png',dpi=80)
plt.close(fig)
