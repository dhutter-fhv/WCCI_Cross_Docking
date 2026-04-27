from ortools.sat.python import cp_model


# -*- coding: utf-8 -*-
"""
Created on Fri Jan 16 15:45:06 2026

@author: tst
"""

#Read Data
filename = r'<path to file>'
def run(filename, bales, picking_order, material_attributes, in_boxes, bale_size, color_ids, design_ids):

    history = [(0, float('inf'), -float('inf'))]

    class SolutionPrinter(cp_model.CpSolverSolutionCallback):
        def __init__(self):
            cp_model.CpSolverSolutionCallback.__init__(self)

        def on_solution_callback(self):
            if self.objective_value < history[-1][1] or self.best_objective_bound > history[-1][2]:
                print('[Callback] Registered new solution in history.')
                history.append((self.wall_time, self.objective_value, self.best_objective_bound))

    n = 60 #Anzahl Bereitstellungsplätze
    #m = 24 #Anzahl Produkte in Ballen

    f = open(filename)
    nb_b = len(in_boxes)
    nb_m = len(material_attributes)
    nb_d = len(design_ids)
    nb_f = len(color_ids)
    Nt = len(bales)
    m = bale_size
    len_in = len(picking_order)
    #lines = f.readlines()
    #sl = lines[1].split()
    #nb_b = int(sl[0])
    #nb_m = int(sl[1])
    #nb_d = int(sl[2])
    #nb_f = int(sl[3])
    #Nt = int(sl[4])
    #m = int(sl[5])

    #n_t = [n for i in range(Nt)] #Anzahl Bereitstellungsplätze falls nicht konstant

    #len_in = len(lines)-2
    materials = [0 for k in range(len_in)]
    boxes = [0 for k in range(len_in)]
    designs = [0 for k in range(len_in)]
    farben = [0 for k in range(len_in)]

    for k in range(len(picking_order)):
        #line = picking_order[k].split()
        boxes[k] =  picking_order[k][0]#int(line[0])
        materials[k] = in_boxes[boxes[k]][1]#int(line[1])
        designs[k] = material_attributes[materials[k]][1]# line[2]
        farben[k] =  material_attributes[materials[k]][0]#int(line[3])

    materialID = list(set(materials))
    nb_materials = len(materialID)

    tablarID = list (set(boxes))
    nb_boxes = len(tablarID)

    designID = list (set(designs))
    nb_designs = len(designID)

    farbeID = list (set(farben))
    nb_farben = len(farbeID)

    nb_material_in_box = [[0 for i in range(nb_materials)] for j in range(nb_boxes)]
    box_farbe = [0 for j in range(nb_boxes)]
    box_design =  [0 for j in range(nb_boxes)]

    for k in range(len_in):
        idx_m = materialID.index(materials[k])
        idx_b = tablarID.index(boxes[k])
        idx_f = farbeID.index(farben[k])
        idx_d = designID.index(designs[k])
        
        nb_material_in_box[idx_b][idx_m] +=1
        box_farbe[idx_b] = idx_f
        box_design[idx_b] = idx_d

    nb_material = [0 for j in range(nb_boxes) ]
    for j in range(nb_boxes):
        ind = [i for i, val in enumerate(nb_material_in_box[j]) if val != 0]
        nb_material[j] = sum(nb_material_in_box[j][k] for k in ind)
        
    max_box = max(nb_material)

    O = range(nb_boxes)
    B = range(Nt)
    C = range(nb_farben)
    G = range(nb_designs)

    nb_O = len(O)
    nb_B = len(B)

    tablar = dict(zip(O,tablarID))
    q = dict(zip(O,nb_material))
    color = dict(zip(O,box_farbe))
    design = dict(zip(O,box_design))

    m_t = [m for i in range(Nt)] #Anzahl Produkte in Ballen falls nicht konstant
    m_t[-1] = len_in - sum(m_t[0:Nt-1])
    C_b = dict(zip(B,m_t))

    D_in = n

    wA, wC, wG = 1, 100, 10
    wL = wA
    scale = 1#100


    mdl = cp_model.CpModel()

    X = [[mdl.NewIntVar(0, min(C_b[b],q[o]), f"X_{b}_{o}") for o in O] for b in B] #Anzahl Von Tablar o in Ballen b
    Y = [[mdl.NewBoolVar(f"Y_{b}_{o}") for o in O] for b in B] # 1 wenn o zu b in Tunnel
    A = [[mdl.NewBoolVar(f"A_{b}_{o}") for o in O] for b in B] # 1 wenn o zu b in Tunnel ankommt 
    #T = [[mdl.NewBoolVar(f"T_{b}_{o}") for o in range(nb_B+1)] for b in range(nb_B+1)] # 1 wenn o zu b in Tunnel ankommt oder weggeht
    L = [[mdl.NewBoolVar(f"L_{b}_{o}") for o in O] for b in B] # 1 wenn o zu b aus Tunnel ausgelagert wird
    deltaA = [mdl.NewIntVar(0, D_in*scale, f"deltaA_{b}") for b in B] # Abweichung zu durchschnittlicher Ankunftszahl
    #deltaT = [mdl.NewIntVar(0, D_in*scale, f"deltaT_{b}") for b in range(nb_B+1)] # Abweichung zu durchschnittlicher Ankunftszahl
    deltaL = [mdl.NewIntVar(0, D_in*scale, f"deltaL_{b}") for b in B] # Abweichung zu durchschnittlicher Abtransportzahl
    deltaC = [[mdl.NewIntVar(0, C_b[b]*scale, f"deltaC_{b}_{c}") for c in C] for b in B] # Abweichung zu durchschnittlicher Anzahl gleiche Farben in b
    deltaG = [[mdl.NewIntVar(0, C_b[b]*scale, f"deltaG_{b}_{g}") for g in G] for b in B] # Abweichung zu durchschnittlicher Anzahl gleiches Design in b

    # All items used
    for o in O:
        mdl.add(sum(X[b][o] for b in B) == q[o])
    # No storage
    for o in O:
        for b in B:
            mdl.add(X[b][o] <= q[o] * Y[b][o])
    # Inbound docks
    for b in B:
        mdl.add(sum(Y[b][o] for o in O) <= D_in)
    # Outbound capacity
    for b in B:
        mdl.add(sum(X[b][o] for o in O) == C_b[b])
    # Arrivals / leavings
    for o in O:
        for b in B:
            if b == 0:
                mdl.add(A[b][o] == Y[b][o])
            else:
                mdl.AddMaxEquality(A[b][o], [(Y[b][o] - Y[b-1][o]),0])

            if b == nb_B-1:
                mdl.add(L[b][o] == Y[b][o])
            else:
                mdl.AddMaxEquality(L[b][o],[(Y[b][o] - Y[b+1][o]),0])
                
            mdl.add(L[b][o] + A[b][o] <= 1)
                
            # if b == 0:
            #     mdl.add(T[b][o] == Y[b][o])
            # elif b <= nb_B-1:
            #     mdl.add(T[b][o] == abs(Y[b+1][o] - Y[b][o]))
            # else:
            #     mdl.add(T[b][o] == Y[b][o])

    # Traffic balancing
    # avg_tr = 2*nb_O/(nb_B+1)
    # avg_tr_sc = int(round(avg_tr * scale))

    # for b in range(nb_B+1):
    #     traffic_b_sc = sum(T[b][o] for o in O)*scale
    #    mdl.add(abs(traffic_b_sc - avg_tr_sc)  ==deltaT[b])

    # Arrival balancing
    avg_arr = nb_O/nb_B
    avg_arr_sc = int(round(avg_arr * scale))
    #avg_arr = gp.quicksum(a[o,b] for o in O for b in B) / len(B)

    for b in B:
        arrivals_b_sc = sum(A[b][o] for o in O)*scale
        mdl.AddAbsEquality(deltaA[b],(arrivals_b_sc - avg_arr_sc))
            
    # Leavings balancing
    avg_l = nb_O/nb_B
    avg_l_sc = int(round(avg_l * scale))
    #avg_l = sum(L[o,b] for o in O for b in B) / len(B)

    for b in B:
        leavings_b_sc = sum(L[b][o] for o in O)*scale
        mdl.AddAbsEquality(deltaL[b],(leavings_b_sc - avg_l_sc))
        

    # Color balance
    for c in C:
        avg_c = sum(q[o] for o in O if color[o]==c) / len(B)
        avg_c_sc = int(round(avg_c * scale))
        for b in B:
            use_c_b_sc = sum(X[b][o] for o in O if color[o]==c) * scale
            mdl.AddAbsEquality(deltaC[b][c],(use_c_b_sc - avg_c_sc))
            
    # Design balance
    for g in G:
        avg_g = sum(q[o] for o in O if design[o]==g) / len(B)
        avg_g_sc = int(round(avg_g * scale))
        for b in B:
            use_g_b_sc = sum(X[b][o] for o in O if design[o]==g) * scale
            mdl.AddAbsEquality(deltaG[b][g],(use_g_b_sc - avg_g_sc))
            
    # Objective
    mdl.minimize(
        wA * sum(deltaA[b] for b in B)
    + wL * sum(deltaL[b] for b in B)
    + wC * sum(deltaC[b][c] for c in C for b in B)
    + wG * sum(deltaG[b][g] for g in G for b in B)
    )

    #optimize
    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = 600#60*5  # s time limit
    solver.parameters.num_search_workers = 8
    solver.parameters.log_search_progress = True
    print('Start solve')
    status = solver.solve(mdl, SolutionPrinter())

    objective = float('inf')
    if status == cp_model.OPTIMAL or status == cp_model.FEASIBLE:
        print("We have a solution.")
        objective = solver.objective_value
    else:
        print("Help?! No solution available! :( ")
    X_sol = [[solver.Value(X[b][o]) for o in O] for b in B]
    Y_sol = [[solver.Value(Y[b][o]) for o in O] for b in B]
    A_sol = [[solver.Value(A[b][o]) for o in O] for b in B]
    L_sol = [[solver.Value(L[b][o]) for o in O] for b in B]
    print("Objective:", solver.objective_value)



    print('ende')
    return objective/100, status, history, X_sol, Y_sol, A_sol, L_sol
