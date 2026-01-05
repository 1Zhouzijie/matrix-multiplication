import gurobipy as gp
from gurobipy import GRB
import numpy as np
from collections import defaultdict


# parameters
timelimit = 100
# random_p = 200



# Constants
num_x = 16
num_Y = 10


#1.生成P_i

def remove_duplcate(P_terms):
    unique_P_terms = []
    seen = set()
    for pt in P_terms:
        tup = tuple(sorted(pt.items()))
        if tup not in seen:
            unique_P_terms.append(pt)
            seen.add(tup)
    return unique_P_terms

P_terms = []

'''
#随机项
gamma_list = np.random.randint(-1, 2, size=(random_p, num_x))
beta_list = np.random.randint(-1, 2, size=(random_p, num_x))
for i in range(random_p):
    terms = {}
    for k in range(num_x):
        for l in range(num_x):
            coef = gamma_list[i, k] * beta_list[i, l]
            if coef != 0:
                terms[(k, l)] = coef
    P_terms.append(terms)
'''

#（X_i * X_j）
for i in range(num_x):
    for j in range(num_x):
        if i <= j:
            terms = defaultdict(int)
            terms[(i, j)] += 1
            P_terms.append(dict(terms))


#（X_i * (X_j +/- X_k)）

for i in range(num_x):
    for j in range(num_x):
        for k in range(j + 1, num_x):
            if i != j and i != k:
                terms1 = defaultdict(int)
                terms1[(min(i, j), max(i, j))] += 1
                terms1[(min(i, k), max(i, k))] += 1
                P_terms.append(dict(terms1))
                terms2 = defaultdict(int)
                terms2[(min(i, j), max(i, j))] += 1
                terms2[(min(i, k), max(i, k))] -= 1
                P_terms.append(dict(terms2))

#(X_a +/- X_b)(X_c +/- X_d)

for a in range(num_x):
    for b in range(a + 1, num_x):
        for c in range(a, num_x):
            for d in range(c + 1, num_x):
                pair1 = (a, b)
                pair2 = (c, d)
                if pair1 > pair2:
                    continue

                for sign_b in [1, -1]:
                    for sign_d in [1, -1]:
                        terms = defaultdict(int)

                        i, j = min(a, c), max(a, c)
                        terms[(i, j)] += 1
                        i, j = min(a, d), max(a, d)
                        terms[(i, j)] += sign_d
                        i, j = min(b, c), max(b, c)
                        terms[(i, j)] += sign_b
                        i, j = min(b, d), max(b, d)
                        terms[(i, j)] += sign_b * sign_d

                        P_terms.append(terms)


#P_terms = remove_duplcate(P_terms)


num_P = len(P_terms)
print(f'共生成了{num_P}个P_i')


#2.求解模型
model = gp.Model("matrix_minimize")
alpha1 = model.addVars(num_Y, num_P, vtype=GRB.BINARY,  name="alpha1")
alpha2 = model.addVars(num_Y, num_P, vtype=GRB.BINARY,  name="alpha2")
theta = model.addVars(num_P, vtype=GRB.BINARY, name="theta")

print("check apple\n")

Y_terms = [
    {(0, 0): 1, (1, 1): 1, (2, 2): 1, (3, 3): 1},
    {(0, 4): 1, (1, 5): 1, (2, 6): 1, (3, 7): 1},
    {(0, 8): 1, (1, 9): 1, (2, 10): 1, (3, 11): 1},
    {(0, 12): 1, (1, 13): 1, (2, 14): 1, (3, 15): 1},
    {(4, 4): 1, (5, 5): 1, (6, 6): 1, (7, 7): 1},
    {(4, 8): 1, (5, 9): 1, (6, 10): 1, (7, 11): 1},
    {(4, 12): 1, (5, 13): 1, (6, 14): 1, (7, 15): 1},
    {(8, 8): 1, (9, 9): 1, (10, 10): 1, (11, 11): 1},
    {(8, 12): 1, (9, 13): 1, (10, 14): 1, (11, 15): 1},
    {(12, 12): 1, (13, 13): 1, (14, 14): 1, (15, 15): 1}
    ]


cnt_row = 0

for y in range(num_Y):
    for k in range(num_x):
        for l in range(k, num_x):


            # lhs = gp.quicksum((alpha1[y, p]- alpha2[y, p]) * P_terms[p].get((k, l), 0) for p in range(num_P))

            lhs = 0
            for p in range(num_P):
                coef = P_terms[p].get((k, l), 0)
                if coef != 0:
                    lhs += coef * (alpha1[y, p] - alpha2[y, p])

            rhs = Y_terms[y].get((k, l), 0)
            model.addConstr(lhs == rhs, name=f"Y_{y+1}_term_{k+1}_{l+1}")
            cnt_row += 1


print(f"check cnt_row = {cnt_row}\n")


##############
# heuristics #
##############
for y in range(num_Y):
    collection = set()
    for k in range(num_x):
        for l in range(k, num_x):
            for p in range(num_P):
                coef = P_terms[p].get((k, l), 0)
                if coef != 0:
                    collection.add((y,p))

    LHS = 0
    for index, item in enumerate(collection):
        y = item[0]
        p = item[1]
        LHS += alpha1[y, p] + alpha2[y,p]
    RHS = 4
    model.addConstr(LHS <= RHS, name=f"Heur_{y+1}_term_{k+1}_{l+1}")
    cnt_row += 1


print(f"check222 cnt_row = {cnt_row}\n")


for y in range(num_Y):
    for p in range(num_P):
        model.addConstr(theta[p] >= (alpha1[y, p] + alpha2[y, p]), name=f"theta_alpha_{y}_{p}")
        cnt_row += 1

print(f"check333 cnt_row = {cnt_row}\n")


# print("check apple 222\n")

# for y in range(num_Y):
#     for p in range(num_P):
#         model.addConstr((alpha1[y, p] + alpha2[y, p]) <= 1, name=f"alpha_{y}_{p}")


print('Building a model ---> Done!!!')


model.setObjective(gp.quicksum(theta[p] * 1 for p in range(num_P)), GRB.MINIMIZE)
model.setParam('TimeLimit', timelimit)

# model.write("model.lp")

model.optimize()
#model.computeIIS()
#model.write('iismodel.ilp')

# model.computeIIS()
# model.write('iismodel.ilp')

#3.输出结果
for y in range(num_Y):
    print(f"\nY_{y+1} 选中的 P_i 及其系数:")
    for p in range(num_P):
        if (alpha1[y, p].X - alpha2[y, p].X) != 0:
            expr_str = " + ".join([f"{coef:+d}*X{i+1}*X{j+1}" for (i, j), coef in P_terms[p].items()])
            print(f"  P_{p}: alpha={int(alpha1[y, p].X - alpha2[y, p].X)}; 表达式: {expr_str}")