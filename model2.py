import gurobipy as gp
from gurobipy import GRB
import numpy as np
from collections import defaultdict
import json
from generate_pterms import CombinationGenerator


timelimit = 300

num_x = 16
num_Y = 10


gen = CombinationGenerator(num_x=16, num_Y=10)
gen.generate_all(include=["1*1", "1*2", '1*3', '2*2', '2*3'])
P_terms = gen.get_terms()


num_P = len(P_terms)
print(f'共生成了{num_P}个P_i')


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




# the first model
all_solutions = []

for idx, y in enumerate(Y_terms):
    cnt = 0

    print(f'solve for Y_{idx}')
    model = gp.Model("matrix_minimize")

    alpha = model.addVars(num_P, vtype=GRB.INTEGER, lb=-1, ub=1, name="alpha")
    nonzero = model.addVars(num_P, vtype=GRB.BINARY, name="nonzero")

    for k in range(num_x):
        for l in range(k, num_x):
            lhs = 0
            for p in range(num_P):
                coef = P_terms[p].get((k, l), 0)
                if coef != 0:
                    lhs += coef * alpha[p]

            rhs = y.get((k, l), 0)
            model.addConstr(lhs == rhs, name=f"term_{k+1}_{l+1}")
            cnt += 1
    print(f'check cnt {cnt}')

    for p in range(num_P):
        model.addConstr(alpha[p] <= nonzero[p], name=f"link1_{p}")
        model.addConstr(alpha[p] >= -nonzero[p], name=f"link2_{p}")


    #model.addConstr(
    #   gp.quicksum(nonzero[p] for p in range(num_P)) <= 100,
    #    name=f"limit"
    #)


    print('Building a model Done !!! ')


    model.setObjective(gp.quicksum(nonzero[p] for p in range(num_P)))
    model.setParam('TimeLimit', timelimit)
    model.setParam('PoolSolutions', 10)
    model.setParam('PoolSearchMode', 2)
    model.setParam('PoolGap', 0.0)

    model.optimize()

    solutions = []

    if model.status == GRB.OPTIMAL or model.status == GRB.TIME_LIMIT:
        num_solutions = min(model.SolCount, 10)
        print(f"Found {num_solutions} solutions for Y_{idx}")

        for sol_idx in range(num_solutions):
            model.setParam(GRB.Param.SolutionNumber, sol_idx)

            solution = {}
            for p in range(num_P):
                val = alpha[p].Xn
                if abs(val) > 0.99:
                    solution[p] = int(round(val))

            solutions.append(solution)
    else:
        print(f"No solution found for Y_{idx}. Status: {model.status}")

    all_solutions.append(solutions)


with open("all_solutions_detailed_2.json", "w") as f:
    structured_data = []
    for j, solutions in enumerate(all_solutions):
        y_data = {"Y_index": j, "solutions": []}
        for m, solution in enumerate(solutions):
            sol_dict = {str(k): v for k, v in solution.items()}
            y_data["solutions"].append({
                "solution_index": m,
                "p_terms_count": len(solution),
                "p_terms": sol_dict
            })
        structured_data.append(y_data)
    json.dump(structured_data, f, indent=2)

print("详细解决方案已保存到 all_solutions_detailed_2.json")


# the second model
I = set()
for y_solution in all_solutions:
    for solution in y_solution:
        for p_idx in solution.keys():
            I.add(p_idx)

model = gp.Model("covering_problem")

z = model.addVars(I, vtype=GRB.BINARY, name="z")

theta = {}
for j, y_solutions in enumerate(all_solutions):
    theta[j] = model.addVars(range(len(y_solutions)), vtype=GRB.BINARY, name=f"theta_{j}")

print('check the building of variables')

cnt_row = 0

# constraint1
for j, y_solutions in enumerate(all_solutions):
    for m, solution in enumerate(y_solutions):
        p_indices = list(solution.keys())
        model.addConstr(
            gp.quicksum( (1 - z[i]) for i in p_indices) + theta[j][m] >= 1,
            name=f"cover1_{j}_{m}"
        )
        cnt_row += 1

print(f"check cnt_row = {cnt_row}\n")

# constraint2
for j, y_solutions in enumerate(all_solutions):
    for m, solution in enumerate(y_solutions):
        for i in solution.keys():
            model.addConstr(z[i] >= theta[j][m], name=f"cover2_{j}_{m}_{i}")
            cnt_row += 1

print(f"check cnt_row = {cnt_row}\n")

# constraint3
for j in range(len(all_solutions)):
    model.addConstr(
        gp.quicksum(theta[j][m] for m in range(len(all_solutions[j]))) >= 1,
        name=f"select_one_{j}"
    )
    cnt_row += 1

print(f"check cnt_row = {cnt_row}\n")

print('Building a model ---> Done!!!')

# objective
model.setObjective(gp.quicksum(z[i] for i in I), GRB.MINIMIZE)


model.setParam('TimeLimit', 200)
model.optimize()
