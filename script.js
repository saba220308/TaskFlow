
// TASK SEARCH AND FILTER

const searchInput = document.getElementById("taskSearch");
const statusFilter = document.getElementById("statusFilter");
const priorityFilter = document.getElementById("priorityFilter");

const taskCards = document.querySelectorAll(".advanced-task-card");
const emptyMessage = document.getElementById("emptyMessage");

function filterTasks() {

    const search = searchInput.value.toLowerCase();
    const status = statusFilter.value;
    const priority = priorityFilter.value;

    let visibleCount = 0;

    taskCards.forEach(card => {

        const title = card.dataset.title;
        const description = card.dataset.description;
        const taskStatus = card.dataset.status;
        const taskPriority = card.dataset.priority;

        const matchesSearch =
            title.includes(search) ||
            description.includes(search);

        const matchesStatus =
            status === "All" || taskStatus === status;

        const matchesPriority =
            priority === "All" || taskPriority === priority;

        const visible =
            matchesSearch &&
            matchesStatus &&
            matchesPriority;

        card.style.display = visible ? "block" : "none";

        if (visible) {
            visibleCount++;
        }

    });

    emptyMessage.style.display =
        visibleCount === 0 ? "block" : "none";
}

searchInput.addEventListener("input", filterTasks);
statusFilter.addEventListener("change", filterTasks);
priorityFilter.addEventListener("change", filterTasks);
