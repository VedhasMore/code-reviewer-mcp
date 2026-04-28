studentGrades = {"Alice": [85, 92, 78], "Bob": [70, 65, 80], "Charlie": [95, 88, 92]}

def calcAverage(grades):
    Total = 0
    for g in grades:
        Total += g
    return Total / len(grades)

Results = {}
for student, grades in studentGrades.items():
    avg = calcAverage(grades)
    Results[student] = avg

for student, avg in Results.items():
    print(student + " average: " + str(avg))