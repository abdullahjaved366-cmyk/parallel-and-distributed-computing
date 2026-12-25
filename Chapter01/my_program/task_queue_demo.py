import time

# Queue of simple compute tasks
tasks = [1000, 2000, 3000, 4000]
print("Initial tasks:", tasks)

# Update the task list
tasks.append(5000)
tasks.remove(1000)
print("Updated tasks:", tasks)


def process_task(n):
    return sum(i * i for i in range(n))


# Run tasks sequentially and measure elapsed time
start = time.perf_counter()
results = []
for task in tasks:
    results.append(process_task(task))
elapsed = time.perf_counter() - start

for task, result in zip(tasks, results):
    print(f"Task {task} -> sum of squares: {result}")

print(f"Completed {len(tasks)} tasks sequentially in {elapsed:.6f} seconds")
