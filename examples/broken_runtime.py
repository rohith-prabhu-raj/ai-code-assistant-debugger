# Example with a runtime error (ZeroDivisionError on empty list)
def average_marks(marks):
    return sum(marks) / len(marks)


print(average_marks([]))
