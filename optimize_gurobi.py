# -*- coding: utf-8 -*-
"""
Created on Fri Jan 16 08:55:19 2026

@author: tst
"""
import gurobipy as gp
from gurobipy import GRB

import math

#Read Data
filename = r'<path to file>'

def run(filename):
    n = 60 #Anzahl Bereitstellungsplätze
    m = 24 #Anzahl Produkte in Ballen

    f = open(filename)

    lines = f.readlines()
    sl = lines[1].split()
    nb_b = int(sl[0])
    nb_m = int(sl[1])
    nb_d = int(sl[2])
    nb_f = int(sl[3])
    Nt = int(sl[4])
    m = int(sl[5])

    #n_t = [n for i in range(Nt)] #Anzahl Bereitstellungsplätze falls nicht konstant

    len_in = len(lines)-2
    materials = [0 for k in range(len_in)]
    boxes = [0 for k in range(len_in)]
    designs = [0 for k in range(len_in)]
    farben = [0 for k in range(len_in)]

    for k in range(len_in):
        line = lines[k + 2].split()
        boxes[k] =  int(line[0])
        materials[k] = int(line[1])
        designs[k] =  line[2]
        farben[k] =  int(line[3])

    materialID = list(set(materials))   
    nb_materials = len(materialID)

    tablarID = list (set(boxes))
    nb_boxes = len(tablarID)

    designID = list (set(designs))
    nb_designs = len(designID)

    farbeID = list (set(farben))
    nb_farben = len(farbeID)

    nb_material_in_box = [[0 for i in range(nb_materials)] for j in range(nb_boxes)]
    material_is_in_box =  [[0 for i in range(nb_materials)] for j in range(nb_boxes)]
    material_farbe = [[0 for i in range(nb_materials)] for f in range(nb_farben)]
    material_design = [[0 for i in range(nb_materials)] for d in range(nb_designs)]
    box_farbe = [0 for j in range(nb_boxes)]
    box_design =  [0 for j in range(nb_boxes)]

    for k in range(len_in):
        idx_m = materialID.index(materials[k])
        idx_b = tablarID.index(boxes[k])
        idx_f = farbeID.index(farben[k])
        idx_d = designID.index(designs[k])
        
        nb_material_in_box[idx_b][idx_m] +=1
        material_is_in_box[idx_b][idx_m] = 1
        material_farbe[idx_f][idx_m] = 1
        material_design[idx_d][idx_m] = 1
        box_farbe[idx_b] = idx_f
        box_design[idx_b] = idx_d

    nb_material = [0 for j in range(nb_boxes) ]    
    for j in range(nb_boxes):
        ind = [i for i, val in enumerate(nb_material_in_box[j]) if val != 0]
        nb_material[j] = sum(nb_material_in_box[j][k] for k in ind)
        
    #max_box = max(nb_material)


    O = range(nb_boxes)
    B = range(Nt)
    C = range(nb_farben)
    G = range(nb_designs)

    nb_O = len(O)
    nb_B = len(B)

    b = dict(zip(O,tablarID))
    q = dict(zip(O,nb_material))
    color = dict(zip(O,box_farbe))
    design = dict(zip(O,box_design))

    m_t = [m for i in range(Nt)] #Anzahl Produkte in Ballen falls nicht konstant
    m_t[-1] = len_in - sum(m_t[0:Nt-1])
    C_b = dict(zip(B,m_t))

    D_in = 60

    wA, wC, wG = 1, 100, 10
    wL = wA

    # ------------------
    # MODEL
    # ------------------
    m = gp.Model("cross_dock_preemptive")

    x = m.addVars(O, B, vtype=GRB.INTEGER, lb=0, name="x")
    y = m.addVars(O, B, vtype=GRB.BINARY, name="y")
    a = m.addVars(O, B, vtype=GRB.BINARY, name="a")
    l = m.addVars(O, B, vtype=GRB.BINARY, name="l")

    deltaA = m.addVars(B, lb=0, name="deltaA")
    deltaL = m.addVars(B, lb=0, name="deltaL")
    deltaC = m.addVars(C, B, lb=0, name="deltaC")
    deltaG = m.addVars(G, B, lb=0, name="deltaG")

    # All items used
    for o in O:
        m.addConstr(gp.quicksum(x[o,b] for b in B) == q[o])

    # No storage
    for o in O:
        for b in B:
            m.addConstr(x[o,b] <= q[o] * y[o,b])

    # Inbound docks
    for b in B:
        m.addConstr(gp.quicksum(y[o,b] for o in O) <= D_in)

    # Outbound capacity
    for b in B:
        m.addConstr(gp.quicksum(x[o,b] for o in O) == C_b[b])

    # Arrivals / leavings
    for o in O:
        for b in B:
            if b == 0:
                m.addConstr(a[o,b] >= y[o,b])
            else:
                m.addConstr(a[o,b] >= y[o,b] - y[o,b-1])

            if b == len(B)-1:
                m.addConstr(l[o,b] >= y[o,b])
            else:
                m.addConstr(l[o,b] >= y[o,b] - y[o,b+1])

    # Arrival balancing
    avg_arr = nb_O/nb_B
    #print(f'arrivals: {avg_arr}')
    #avg_arr = gp.quicksum(a[o,b] for o in O for b in B) / len(B)

    for b in B:
        arrivals_b = gp.quicksum(a[o,b] for o in O)
        m.addConstr(arrivals_b - avg_arr <= deltaA[b])
        m.addConstr(avg_arr - arrivals_b <= deltaA[b])
        
    # Leavings balancing
    avg_l = nb_O/nb_B
    #print(f'leavings: {avg_l}')
    #avg_l = gp.quicksum(l[o,b] for o in O for b in B) / len(B)

    for b in B:
        leavings_b = gp.quicksum(l[o,b] for o in O)
        m.addConstr(leavings_b - avg_l <= deltaL[b])
        m.addConstr(avg_l - leavings_b <= deltaL[b])

    # Color balance
    for c in C:
        avg_c = gp.quicksum(x[o,b] for o in O if color[o]==c for b in B) / len(B)
        for b in B:
            use_c_b = gp.quicksum(x[o,b] for o in O if color[o]==c)
            m.addConstr(use_c_b - avg_c <= deltaC[c,b])
            m.addConstr(avg_c - use_c_b <= deltaC[c,b])
        #print(f'color: {avg_c}')
    # Design balance
    for g in G:
        avg_g = gp.quicksum(x[o,b] for o in O if design[o]==g for b in B) / len(B)
        for b in B:
            use_g_b = gp.quicksum(x[o,b] for o in O if design[o]==g)
            m.addConstr(use_g_b - avg_g <= deltaG[g,b])
            m.addConstr(avg_g - use_g_b <= deltaG[g,b])
        #print(f'design: {avg_g}')

    # Objective
    m.setObjective(
        wA * gp.quicksum(deltaA[b] for b in B)
    + wL * gp.quicksum(deltaL[b] for b in B)
    + wC * gp.quicksum(deltaC[c,b] for c in C for b in B)
    + wG * gp.quicksum(deltaG[g,b] for g in G for b in B),
    GRB.MINIMIZE
    )
    m.update()
    m.setParam('Timelimit', 600)
    #m.display()
    m.optimize()
    m.update()
    objective = float('inf')
    #Display result
    if m.status != GRB.OPTIMAL:
        print("No optimal solution")
        objective = m.ObjVal
    m.write('test.sol')
    arr = []
    arr = [arrival.X for arrival in a.values()]
    lea = [leaving.X for leaving in l.values()]
    return objective, m.status, x.values(), y.values(), arr, lea#a.values(), l.values()


if __name__ == '__main__':
    files = ['<file names>']
    path = r'<path to files>'
    #path = r'C:/user'
    results = []
    for file in files:
        objective, status, X_sol, Y_sol, A_sol, L_sol = run(path+file)
        results.append(f'{file};{objective};{status};{X_sol};{Y_sol};{A_sol};{L_sol}\n')

    with open('results_gurobi.csv', 'w') as f:
        f.writelines(results)    
    print('ende')


