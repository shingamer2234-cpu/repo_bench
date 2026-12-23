def apply(source,v):
    anchor='                    can_c3, excess_n1 = parity.should_run_c3(len_n1, float(data["L"]))'
    assert source.count(anchor)==1
    snippet='''                    abc0=time.perf_counter()
                    abc_v="@"
                    abc_n=best_n+1
                    abc_log=log["abc"]=dict(variant=abc_v,entered=False,before=best_n,fit=False)
                    try:
                        # Do not steal near-C3 time. Rectangles already have the specialized path.
                        if mode in ("R","D") or abc_n>ub or npk*abc_n>1200:
                            abc_log["skip"]="specialized_or_cap"
                        elif (abc_v=="B" and npk>18) or any("radius" in piece for piece in data["pieces"]):
                            abc_log["skip"]="cell_domain"
                        elif n_n1==abc_n and len_n1<=float(data["L"])*1.010000000001:
                            abc_log["skip"]="keep_c3"
                        elif work_deadline-abc0<C3_MIN_RUN_S+5.0:
                            abc_log["skip"]="budget"
                        else:
                            import abcbridge
                            abc_strip=p_n1 if n_n1==abc_n else None
                            abc_end=min(work_deadline-(C3_MIN_RUN_S+1.5),abc0+(26 if mode=="M" else 17))
                            abc_alt=abcbridge.run(abc_v,data,blocks,abc_strip,abc_n,abc_end,seed,best,ub,abc_log)
                            if abc_alt and len(abc_alt)%npk==0 and time.perf_counter()<work_deadline-3.0:
                                abc_count=len(abc_alt)//npk
                                abc_alt,abc_len,abc_lo,abc_hi=_normalize_x_and_align_y(data,abc_alt)
                                abc_log.update(count=abc_count,length=abc_len,old_len=len_n1 if math.isfinite(len_n1) else None)
                                if abc_count>=abc_n and abc_lo>=-1e-6 and abc_hi<=data["W"]+1e-6:
                                    if abc_len<=data["L"]+1e-6:
                                        abc_out=sb.to_output(data,st.warm_doc(data,abc_alt,abc_count))
                                        abc_log['fit']=update_incumbent(abc_out,'abc_'+abc_v)
                                        pnh_fit=pnh_fit or abc_log['fit']
                                        abc_log.update(checked=abc_log['fit'],gain=best_n-abc_log['before'])
                                    elif not pnh_fit and abc_count==abc_n and abc_len<len_n1 and abc_len<=1.01*data["L"] and work_deadline-time.perf_counter()>C3_MIN_RUN_S:
                                        abc_wide=dict(data,L=int(math.ceil(abc_len+2)))
                                        abc_out=sb.to_output(abc_wide,st.warm_doc(abc_wide,abc_alt,abc_count))
                                        abc_ok,abc_ver,_=parity.check_with_margin(abc_wide,abc_out)
                                        abc_log['checked']=bool(abc_ok and abc_ver['n']==abc_count)
                                        if abc_log['checked']:
                                            p_n1,len_n1,n_n1,m_n1=abc_alt,abc_len,abc_count,'abc_'+abc_v
                                            abc_log['improved']=True
                    except Exception as abc_err:
                        abc_log['error']=f'{type(abc_err).__name__}: {abc_err}'[:250]
                    abc_log['elapsed_s']=round(time.perf_counter()-abc0,4)
                    rem=work_deadline-time.perf_counter()
'''
    return source.replace(anchor,snippet.replace('@',v)+anchor)
