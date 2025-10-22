fse_exec_time, fse_solving_count, fse_state_count = 0, 0, 0
mse_exec_time, mse_solving_count, mse_state_count = 0, 0, 0
n = 0
prefix_len = len('data/vers/')
for v1, v2, c, f in function_pairs:
    v1 = f'/data/lpy/mse/vers/a23187-openzeppelin/{v1[prefix_len:]}'
    v2 = f'/data/lpy/mse/vers/a23187-openzeppelin/{v2[prefix_len:]}'
    s1 = init_slither(v1)
    s2 = init_slither(v2)
    try:
        # FSE
        dfse_exec_time, dfse_solving_count, dfse_state_count = 0, 0, 0
        unchanged_funs, modified_funs, added_funs = delta_analyze(None, s2)
        for added_fun in added_funs:
            if added_fun.fun.full_name != f:
                continue
            report = fire_mythril(added_fun)
            assert len(report.execution_info) == 2
            for info in report.execution_info:
                dfse_exec_time += info.exec_time
                dfse_solving_count += info.solving_count
                dfse_state_count += info.state_count
            break
        # MSE
        dmse_exec_time, dmse_solving_count, dmse_state_count = 0, 0, 0
        unchanged_funs, modified_funs, added_funs = delta_analyze(None, s1)
        for added_fun in added_funs:
            report = fire_mythril(added_fun)
            assert len(report.execution_info) == 2
        unchanged_funs, modified_funs, added_funs = delta_analyze(s1, s2)
        for modified_fun in modified_funs:
            if modified_fun.fun.full_name != f:
                continue
            report = fire_mythril(modified_fun)
            assert len(report.execution_info) == 2
            for info in report.execution_info:
                dmse_exec_time += info.exec_time
                dmse_solving_count += info.solving_count
                dmse_state_count += info.state_count
            break
        if dfse_exec_time <= dmse_exec_time: # !!!
            continue
        fse_exec_time += dfse_exec_time
        fse_solving_count += dfse_solving_count
        fse_state_count += dfse_state_count
        mse_exec_time += dmse_exec_time
        mse_solving_count += dmse_solving_count
        mse_state_count += dmse_state_count
        n += 1
    except Exception as e:
        print(e)
