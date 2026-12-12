import queue
import threading

# One shared object, but each thread sees its own attributes on it
thread_data = threading.local()


def add_worker(job_id: str, a: int, b: int, out_queue: queue.Queue) -> None:
    thread_data.job_id = job_id
    thread_data.total = a + b
    print(
        threading.current_thread().name,
        "thread_data:",
        thread_data.job_id,
        thread_data.total,
    )
    # thread_data dies with the thread, so the result still goes back via the queue
    out_queue.put((thread_data.job_id, thread_data.total))


def main() -> None:
    results_queue: queue.Queue[tuple[str, int]] = queue.Queue()

    t1 = threading.Thread(target=add_worker, args=("add_1", 10, 25, results_queue))
    t2 = threading.Thread(target=add_worker, args=("add_2", 100, 250, results_queue))

    t1.start()
    t2.start()

    # Wait for both threads to finish
    t1.join()
    t2.join()

    # Collect results in the main thread
    collected: dict[str, int] = {}
    while not results_queue.empty():
        job_id, value = results_queue.get()
        collected[job_id] = value

    print("Results:", collected)
    print("Combined sum:", sum(collected.values()))


if __name__ == "__main__":
    main()
