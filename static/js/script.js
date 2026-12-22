
/* ==========================================
   NUTRITRACK
   Main Application Logic
========================================== */

console.log("NutriTrack is connected!");

// ------------------------------------------
// 1. STORAGE
// ------------------------------------------

function loadData(key, fallback) {
    try {
        const savedData = localStorage.getItem(key);
        return savedData ? JSON.parse(savedData) : fallback;
    } catch (error) {
        console.error("Could not load:", key, error);
        return fallback;
    }
}

function saveData(key, data) {
    try {
        localStorage.setItem(key, JSON.stringify(data));
    } catch (error) {
        console.error("Could not save to localStorage:", key, error);
        showStatusMessage("food-status", "Browser storage quota reached; unable to persist latest entry locally.", "error");
    }
}

let foodEntries = loadData("nutriTrackEntries", []);
let waterEntries = loadData("nutriTrackWater", []);
let weightEntries = loadData("nutriTrackWeight", []);

let selectedFood = null;
let selectedDate = getLocalDate();

let nutritionChart = null;
let macroChart = null;
let weightChart = null;
let weeklyChart = null;


// ------------------------------------------
// 2. DATE HELPERS
// ------------------------------------------

function getLocalDate(date = new Date()) {
    const year = date.getFullYear();
    const month = String(date.getMonth() + 1).padStart(2, "0");
    const day = String(date.getDate()).padStart(2, "0");

    return `${year}-${month}-${day}`;
}

function formatDate(dateString) {
    if (!dateString) return "";

    const parts = dateString.split("-");

    if (parts.length !== 3) return dateString;

    const date = new Date(
        Number(parts[0]),
        Number(parts[1]) - 1,
        Number(parts[2])
    );

    return date.toLocaleDateString("en-US", {
        month: "long",
        day: "numeric",
        year: "numeric"
    });
}

function getLastSevenDays() {
    const dates = [];

    for (let i = 6; i >= 0; i--) {
        const date = new Date();
        date.setDate(date.getDate() - i);
        dates.push(getLocalDate(date));
    }

    return dates;
}


// ------------------------------------------
// 3. GENERAL PAGE ELEMENTS
// ------------------------------------------

const dateElement = document.getElementById("current-date");

if (dateElement) {
    dateElement.textContent = new Date().toLocaleDateString("en-US", {
        weekday: "long",
        year: "numeric",
        month: "long",
        day: "numeric"
    });
}


// ------------------------------------------
// 4. NAVIGATION
// ------------------------------------------

const navigationButtons = document.querySelectorAll(".nav-link");
const pageSections = document.querySelectorAll(".page-section");

function showSection(sectionId) {
    pageSections.forEach(function(section) {
        section.classList.toggle("active", section.id === sectionId);
    });

    navigationButtons.forEach(function(button) {
        button.classList.toggle(
            "active",
            button.dataset.section === sectionId
        );
    });

    if (sectionId === "analytics") {
        updateNutritionCharts();
    }

    if (sectionId === "weight") {
        updateWeightChart();
    }

    if (sectionId === "insights") {
        updateWeeklyInsights();
    }
}

navigationButtons.forEach(function(button) {
    button.addEventListener("click", function() {
        showSection(button.dataset.section);
    });
});


// ------------------------------------------
// 5. NUTRITION CALCULATIONS
// ------------------------------------------

function getDailyNutrition(date) {
    const totals = {
        calories: 0,
        protein: 0,
        fat: 0,
        carbs: 0
    };

    foodEntries
        .filter(function(entry) {
            return entry.date === date;
        })
        .forEach(function(entry) {
            totals.calories += Number(entry.calories) || 0;
            totals.protein += Number(entry.protein) || 0;
            totals.fat += Number(entry.fat) || 0;
            totals.carbs += Number(entry.carbs) || 0;
        });

    return totals;
}

function updateNutritionSummary() {
    const totals = getDailyNutrition(selectedDate);

    document.getElementById("total-calories").textContent =
        totals.calories.toFixed(1) + " kcal";

    document.getElementById("total-protein").textContent =
        totals.protein.toFixed(1) + " g";

    document.getElementById("total-fat").textContent =
        totals.fat.toFixed(1) + " g";

    document.getElementById("total-carbs").textContent =
        totals.carbs.toFixed(1) + " g";

    return totals;
}


// ------------------------------------------
// 6. FOOD DIARY
// ------------------------------------------

const datePicker = document.getElementById("diary-date");
const foodList = document.getElementById("food-list");

if (datePicker) {
    datePicker.value = selectedDate;

    datePicker.addEventListener("change", function() {
        if (!datePicker.value) return;

        selectedDate = datePicker.value;

        selectedFood = null;

        document.getElementById("search-results").textContent = "";

        renderFoodDiary();
        updateDashboard();
    });
}

function renderFoodDiary() {
    foodList.innerHTML = "";

    const entriesForDate = foodEntries.filter(function(entry) {
        return entry.date === selectedDate;
    });

    if (entriesForDate.length === 0) {
        const emptyMessage = document.createElement("p");
        emptyMessage.className = "empty-state";
        emptyMessage.textContent = "No food entries for this date yet.";
        foodList.appendChild(emptyMessage);
    }

    entriesForDate.forEach(function(entry) {
        const item = document.createElement("div");
        item.className = "food-entry";

        const description = document.createElement("p");

        description.textContent =
            entry.name + " — " +
            entry.grams + " g | " +
            Number(entry.calories).toFixed(1) + " kcal | " +
            "Protein: " + Number(entry.protein).toFixed(1) + " g | " +
            "Fat: " + Number(entry.fat).toFixed(1) + " g | " +
            "Carbs: " + Number(entry.carbs).toFixed(1) + " g";

        const removeButton = document.createElement("button");
        removeButton.type = "button";
        removeButton.className = "remove-entry";
        removeButton.textContent = "Remove";

        removeButton.addEventListener("click", function() {
            foodEntries = foodEntries.filter(function(savedEntry) {
                return savedEntry.id !== entry.id;
            });

            saveData("nutriTrackEntries", foodEntries);

            renderFoodDiary();
            updateDashboard();
            updateNutritionCharts();
            updateWeeklyInsights();
        });

        item.appendChild(description);
        item.appendChild(removeButton);
        foodList.appendChild(item);
    });

    updateNutritionSummary();
}


// ------------------------------------------
// 7. INLINE STATUS & SEARCH FOOD DATABASE
// ------------------------------------------

function showStatusMessage(elementId, message, type = "info") {
    const el = document.getElementById(elementId);
    if (!el) return;
    el.textContent = message;
    el.className = `inline-status ${type}`;
    el.hidden = !message;
}

function clearStatusMessage(elementId) {
    const el = document.getElementById(elementId);
    if (!el) return;
    el.textContent = "";
    el.hidden = true;
}

function bindEnterKey(inputId, handler) {
    const input = document.getElementById(inputId);
    if (!input) return;
    input.addEventListener("keydown", function(event) {
        if (event.key === "Enter") {
            event.preventDefault();
            handler();
        }
    });
}

function selectFoodItem(food) {
    selectedFood = food;
    const resultsContainer = document.getElementById("search-results");
    resultsContainer.innerHTML = "";

    const selectedMessage = document.createElement("p");
    const priceText = food.best_price_per_kg_or_liter != null
        ? ` — ${Number(food.best_price_per_kg_or_liter).toFixed(2)} MDL/kg (${food.best_supermarket})`
        : "";
    selectedMessage.textContent =
        `Selected: ${food.description} (${Number(food.calories || 0).toFixed(0)} kcal/100g${priceText})`;

    resultsContainer.appendChild(selectedMessage);
    clearStatusMessage("food-status");
}

async function searchFood(foodName) {
    const resultsContainer = document.getElementById("search-results");

    resultsContainer.textContent = "Searching for food...";
    clearStatusMessage("food-status");

    selectedFood = null;

    try {
        const response = await fetch(
            `/api/search-food?query=${encodeURIComponent(foodName)}`
        );

        const data = await response.json();

        if (!response.ok) {
            resultsContainer.textContent =
                data.error || "Something went wrong.";
            return;
        }

        resultsContainer.innerHTML = "";

        if (data.notice) {
            showStatusMessage("food-status", data.notice, "info");
        }

        if (!data.foods || data.foods.length === 0) {
            resultsContainer.textContent = "No foods found.";
            return;
        }

        data.foods.forEach(function(food) {
            const foodButton = document.createElement("button");
            foodButton.type = "button";

            const metaParts = [];
            if (food.calories != null) {
                metaParts.push(`${Number(food.calories).toFixed(0)} kcal/100g`);
            }
            if (food.best_price_per_kg_or_liter != null) {
                metaParts.push(`${Number(food.best_price_per_kg_or_liter).toFixed(2)} MDL (${food.best_supermarket})`);
            } else if (food.source) {
                metaParts.push(food.source);
            }

            foodButton.textContent = metaParts.length > 0
                ? `${food.description} · ${metaParts.join(" · ")}`
                : food.description;

            foodButton.addEventListener("click", function() {
                selectFoodItem(food);
            });

            resultsContainer.appendChild(foodButton);
        });

    } catch (error) {
        console.error("Food search error:", error);

        resultsContainer.textContent =
            "Could not connect to the food database.";
    }
}

function handleSearchFood() {
    const foodName = document.getElementById("food-search").value.trim();

    if (!foodName) {
        showStatusMessage("food-status", "Please enter a food name before searching.", "error");
        return;
    }

    searchFood(foodName);
}

document.getElementById("search-food").addEventListener("click", handleSearchFood);
bindEnterKey("food-search", handleSearchFood);


// ------------------------------------------
// 8. ADD FOOD TO DIARY
// ------------------------------------------

function getNutrientValue(nutrients, nutrientNames) {
    const names = Array.isArray(nutrientNames) ? nutrientNames : [nutrientNames];
    const nutrient = nutrients.find(function(item) {
        return names.includes(item.nutrientName);
    });

    return nutrient ? Number(nutrient.value) || 0 : 0;
}

function extractMacrosPer100g(food) {
    if (food && food.calories != null) {
        return {
            calories: Number(food.calories),
            protein: Number(food.protein_g || 0),
            fat: Number(food.fat_g || 0),
            carbs: Number(food.carbs_g || 0)
        };
    }

    const nutrients = (food && food.foodNutrients) || [];
    const energy = nutrients.find(function(item) {
        const name = item.nutrientName || "";
        const isEnergyName =
            name === "Energy" ||
            name === "Energy (Atwater General Factors)" ||
            name === "Energy (Atwater Specific Factors)";
        return isEnergyName && String(item.unitName || "").toLowerCase() === "kcal";
    });

    if (!energy) return null;

    return {
        calories: Number(energy.value) || 0,
        protein: getNutrientValue(nutrients, ["Protein"]),
        fat: getNutrientValue(nutrients, ["Total lipid (fat)"]),
        carbs: getNutrientValue(nutrients, ["Carbohydrate, by difference"])
    };
}

function handleAddFood() {
    if (!selectedFood) {
        showStatusMessage("food-status", "Please search for and select a food first.", "error");
        return;
    }

    const grams = Number(document.getElementById("food-grams").value);

    if (!Number.isFinite(grams) || grams <= 0) {
        showStatusMessage("food-status", "Please enter a valid amount in grams (> 0).", "error");
        return;
    }

    const macros = extractMacrosPer100g(selectedFood);

    if (!macros || !Number.isFinite(macros.calories)) {
        showStatusMessage("food-status", "Calorie information is unavailable for this food.", "error");
        return;
    }

    const calories = macros.calories * grams / 100;
    const protein = macros.protein * grams / 100;
    const fat = macros.fat * grams / 100;
    const carbs = macros.carbs * grams / 100;

    const foodEntry = {
        id: Date.now().toString() + Math.random().toString(16).slice(2),
        name: selectedFood.description,
        grams: grams,
        calories: calories,
        protein: protein,
        fat: fat,
        carbs: carbs,
        date: selectedDate
    };

    foodEntries.push(foodEntry);

    saveData("nutriTrackEntries", foodEntries);

    document.getElementById("food-grams").value = "";
    document.getElementById("food-search").value = "";
    document.getElementById("search-results").textContent = "";
    showStatusMessage("food-status", `Added ${grams} g of ${selectedFood.description} (${calories.toFixed(0)} kcal).`, "success");

    selectedFood = null;

    renderFoodDiary();
    updateDashboard();
    updateNutritionCharts();
    updateWeeklyInsights();
}

document.getElementById("add-food").addEventListener("click", handleAddFood);
bindEnterKey("food-grams", handleAddFood);


// ------------------------------------------
// 9. WATER TRACKER
// ------------------------------------------

function getWaterForDate(date) {
    return waterEntries
        .filter(function(entry) {
            return entry.date === date;
        })
        .reduce(function(total, entry) {
            return total + entry.amount;
        }, 0);
}

function updateWaterTracker() {
    const total = getWaterForDate(getLocalDate());

    document.getElementById("water-total").textContent =
        total.toLocaleString("en-US") + " ml";

    const progress = Math.min((total / 2000) * 100, 100);

    document.getElementById("water-progress").style.width =
        progress + "%";

    document.getElementById("water-status").textContent =
        total === 0
            ? "No water entries recorded today yet."
            : total.toLocaleString("en-US") +
              " ml recorded today. This is a record, not a target.";

    document.getElementById("dashboard-water").textContent =
        total.toLocaleString("en-US") + " ml";
}

function addWater(amount) {
    if (!Number.isFinite(amount) || amount <= 0 || amount > 10000) {
        showStatusMessage("water-status-msg", "Please enter a valid water amount (1–10000 ml).", "error");
        return;
    }

    waterEntries.push({
        id: Date.now().toString() + Math.random().toString(16).slice(2),
        amount: amount,
        date: getLocalDate()
    });

    saveData("nutriTrackWater", waterEntries);

    updateWaterTracker();
    updateWeeklyInsights();
    showStatusMessage("water-status-msg", `Recorded +${amount} ml of water.`, "success");
}

document.querySelectorAll("[data-water-amount]").forEach(function(button) {
    button.addEventListener("click", function() {
        addWater(Number(button.dataset.waterAmount));
    });
});

function handleCustomWater() {
    const amount = Number(document.getElementById("custom-water").value);

    if (!Number.isFinite(amount) || amount <= 0) {
        showStatusMessage("water-status-msg", "Please enter a valid amount in millilitres.", "error");
        return;
    }

    addWater(amount);
    document.getElementById("custom-water").value = "";
}

document.getElementById("add-water").addEventListener("click", handleCustomWater);
bindEnterKey("custom-water", handleCustomWater);

let resetWaterPending = false;
let resetWaterTimer = null;

document.getElementById("reset-water").addEventListener("click", function() {
    const resetBtn = document.getElementById("reset-water");
    if (!resetWaterPending) {
        resetWaterPending = true;
        resetBtn.textContent = "Click again to confirm clearing today's water";
        showStatusMessage("water-status-msg", "Click the clear button once more to confirm.", "info");
        clearTimeout(resetWaterTimer);
        resetWaterTimer = setTimeout(function() {
            resetWaterPending = false;
            resetBtn.textContent = "Clear today's water entries";
        }, 4000);
        return;
    }

    clearTimeout(resetWaterTimer);
    resetWaterPending = false;
    resetBtn.textContent = "Clear today's water entries";

    const today = getLocalDate();

    waterEntries = waterEntries.filter(function(entry) {
        return entry.date !== today;
    });

    saveData("nutriTrackWater", waterEntries);

    updateWaterTracker();
    updateWeeklyInsights();
    showStatusMessage("water-status-msg", "Today's water entries have been cleared.", "success");
});


// ------------------------------------------
// 10. WEIGHT TRACKER
// ------------------------------------------

const weightDate = document.getElementById("weight-date");

if (weightDate) {
    weightDate.value = getLocalDate();
}

function renderWeightList() {
    const list = document.getElementById("weight-list");

    list.innerHTML = "";

    const sortedEntries = [...weightEntries].sort(function(a, b) {
        return b.date.localeCompare(a.date);
    });

    if (sortedEntries.length === 0) {
        const emptyMessage = document.createElement("p");
        emptyMessage.className = "empty-state";
        emptyMessage.textContent = "No weight entries recorded yet.";
        list.appendChild(emptyMessage);
        return;
    }

    sortedEntries.forEach(function(entry) {
        const row = document.createElement("p");

        row.textContent =
            formatDate(entry.date) + " — " +
            Number(entry.weight).toFixed(1) + " kg";

        const removeButton = document.createElement("button");
        removeButton.type = "button";
        removeButton.className = "remove-entry";
        removeButton.textContent = "Remove";

        removeButton.addEventListener("click", function() {
            weightEntries = weightEntries.filter(function(savedEntry) {
                return savedEntry.id !== entry.id;
            });

            saveData("nutriTrackWeight", weightEntries);

            renderWeightList();
            updateWeightChart();
            updateDashboard();
        });

        row.appendChild(removeButton);
        list.appendChild(row);
    });
}

function handleAddWeight() {
    const date = document.getElementById("weight-date").value;
    const weight = Number(document.getElementById("weight-value").value);

    if (!date || !Number.isFinite(weight) || weight <= 0 || weight > 500) {
        showStatusMessage("weight-status", "Please enter a valid date and weight (0.1–500 kg).", "error");
        return;
    }

    weightEntries = weightEntries.filter(function(entry) {
        return entry.date !== date;
    });

    weightEntries.push({
        id: Date.now().toString(),
        date: date,
        weight: weight
    });

    saveData("nutriTrackWeight", weightEntries);

    document.getElementById("weight-value").value = "";

    renderWeightList();
    updateWeightChart();
    updateDashboard();
    showStatusMessage("weight-status", `Saved weight entry (${weight.toFixed(1)} kg on ${date}).`, "success");
}

document.getElementById("add-weight").addEventListener("click", handleAddWeight);
bindEnterKey("weight-value", handleAddWeight);


// ------------------------------------------
// 11. CHART HELPERS
// ------------------------------------------

function createChart(canvasId, type, labels, datasets, options = {}) {
    const canvas = document.getElementById(canvasId);

    if (!canvas || typeof Chart === "undefined") {
        return null;
    }

    return new Chart(canvas, {
        type: type,
        data: {
            labels: labels,
            datasets: datasets
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    labels: {
                        color: "#794858",
                        usePointStyle: true,
                        padding: 18
                    }
                }
            },
            scales: type === "pie" || type === "doughnut"
                ? {}
                : {
                    x: {
                        ticks: { color: "#A58B94" },
                        grid: { display: false }
                    },
                    y: {
                        beginAtZero: true,
                        ticks: { color: "#A58B94" },
                        grid: { color: "#F5E8EC" }
                    }
                },
            ...options
        }
    });
}


// ------------------------------------------
// 12. NUTRITION ANALYTICS
// ------------------------------------------

function updateNutritionCharts() {
    const dates = getLastSevenDays();

    const calories = dates.map(function(date) {
        return getDailyNutrition(date).calories;
    });

    const labels = dates.map(function(date) {
        const parts = date.split("-");
        return parts[2] + "/" + parts[1];
    });

    const calorieCanvas = document.getElementById("nutrition-chart");
    const macroCanvas = document.getElementById("macro-chart");

    const hasWeeklyFood = foodEntries.length > 0;
    const totals = getDailyNutrition(selectedDate);
    const hasDailyFood =
        totals.calories > 0 ||
        totals.protein > 0 ||
        totals.fat > 0 ||
        totals.carbs > 0;

    document.getElementById("nutrition-chart-empty").style.display =
        hasWeeklyFood ? "none" : "block";

    document.getElementById("macro-chart-empty").style.display =
        hasDailyFood ? "none" : "block";

    if (calorieCanvas) {
        calorieCanvas.style.display = hasWeeklyFood ? "block" : "none";
    }

    if (macroCanvas) {
        macroCanvas.style.display = hasDailyFood ? "block" : "none";
    }

    if (nutritionChart) {
        nutritionChart.destroy();
        nutritionChart = null;
    }

    if (macroChart) {
        macroChart.destroy();
        macroChart = null;
    }

    if (typeof Chart === "undefined") return;

    if (hasWeeklyFood) {
        nutritionChart = createChart(
            "nutrition-chart",
            "line",
            labels,
            [{
                label: "Calories recorded (kcal)",
                data: calories,
                borderColor: "#B86F83",
                backgroundColor: "rgba(233, 174, 190, 0.25)",
                fill: true,
                tension: 0.35
            }]
        );
    }

    if (hasDailyFood) {
        macroChart = createChart(
            "macro-chart",
            "doughnut",
            ["Protein", "Fat", "Carbohydrates"],
            [{
                data: [
                    totals.protein,
                    totals.fat,
                    totals.carbs
                ],
                backgroundColor: [
                    "#B86F83",
                    "#E9AEBE",
                    "#F2C6D0"
                ],
                borderWidth: 2,
                borderColor: "#FFFFFF"
            }]
        );
    }
}


// ------------------------------------------
// 13. WEIGHT CHART
// ------------------------------------------

function updateWeightChart() {
    const canvas = document.getElementById("weight-chart");
    const emptyMessage = document.getElementById("weight-chart-empty");

    const sortedEntries = [...weightEntries].sort(function(a, b) {
        return a.date.localeCompare(b.date);
    });

    const hasEntries = sortedEntries.length > 0;

    emptyMessage.style.display = hasEntries ? "none" : "block";
    canvas.style.display = hasEntries ? "block" : "none";

    if (!hasEntries || typeof Chart === "undefined") return;

    if (weightChart) weightChart.destroy();

    weightChart = createChart(
        "weight-chart",
        "line",
        sortedEntries.map(function(entry) {
            return entry.date;
        }),
        [{
            label: "Recorded weight (kg)",
            data: sortedEntries.map(function(entry) {
                return entry.weight;
            }),
            borderColor: "#B86F83",
            backgroundColor: "rgba(233, 174, 190, 0.25)",
            fill: true,
            tension: 0.3
        }],
        {
            scales: {
                x: {
                    ticks: { color: "#A58B94" },
                    grid: { display: false }
                },
                y: {
                    ticks: { color: "#A58B94" },
                    grid: { color: "#F5E8EC" }
                }
            }
        }
    );
}


// ------------------------------------------
// 14. WEEKLY INSIGHTS
// ------------------------------------------

function updateWeeklyInsights() {
    const dates = getLastSevenDays();

    const weeklyFood = foodEntries.filter(function(entry) {
        return dates.includes(entry.date);
    });

    const weeklyWater = waterEntries.filter(function(entry) {
        return dates.includes(entry.date);
    });

    const foodDays = new Set(
        weeklyFood.map(function(entry) {
            return entry.date;
        })
    );

    const waterDays = new Set(
        weeklyWater.map(function(entry) {
            return entry.date;
        })
    );

    document.getElementById("insight-food-days").textContent =
        foodDays.size;

    document.getElementById("insight-water-days").textContent =
        waterDays.size;

    document.getElementById("insight-food-count").textContent =
        weeklyFood.length;

    const insightText = document.getElementById("weekly-insight-text");

    insightText.textContent = weeklyFood.length === 0
        ? "No food entries have been recorded this week yet. Your summary will grow as you use your diary."
        : "You recorded " + weeklyFood.length +
          " food entries across " + foodDays.size +
          " different days this week.";

    const canvas = document.getElementById("weekly-chart");
    const emptyMessage = document.getElementById("weekly-chart-empty");

    const hasActivity = weeklyFood.length > 0 || weeklyWater.length > 0;

    canvas.style.display = hasActivity ? "block" : "none";
    emptyMessage.style.display = hasActivity ? "none" : "block";

    if (!hasActivity || typeof Chart === "undefined") return;

    if (weeklyChart) weeklyChart.destroy();

    const foodCounts = dates.map(function(date) {
        return weeklyFood.filter(function(entry) {
            return entry.date === date;
        }).length;
    });

    const waterAmounts = dates.map(function(date) {
        return weeklyWater
            .filter(function(entry) {
                return entry.date === date;
            })
            .reduce(function(total, entry) {
                return total + entry.amount;
            }, 0);
    });

    weeklyChart = createChart(
        "weekly-chart",
        "bar",
        dates.map(function(date) {
            return date.split("-")[2] + "/" + date.split("-")[1];
        }),
        [
            {
                label: "Food entries",
                data: foodCounts,
                backgroundColor: "#E9AEBE",
                borderRadius: 7,
                yAxisID: "y"
            },
            {
                label: "Water (ml)",
                data: waterAmounts,
                backgroundColor: "#B86F83",
                borderRadius: 7,
                yAxisID: "y1"
            }
        ],
        {
            scales: {
                x: {
                    ticks: { color: "#A58B94" },
                    grid: { display: false }
                },
                y: {
                    type: "linear",
                    position: "left",
                    beginAtZero: true,
                    ticks: {
                        color: "#A58B94",
                        stepSize: 1
                    },
                    title: {
                        display: true,
                        text: "Food entries",
                        color: "#794858"
                    },
                    grid: { color: "#F5E8EC" }
                },
                y1: {
                    type: "linear",
                    position: "right",
                    beginAtZero: true,
                    ticks: { color: "#794858" },
                    title: {
                        display: true,
                        text: "Water (ml)",
                        color: "#794858"
                    },
                    grid: { drawOnChartArea: false }
                }
            }
        }
    );
}


// ------------------------------------------
// 15. DASHBOARD
// ------------------------------------------

function updateDashboard() {
    const today = getLocalDate();
    const totals = getDailyNutrition(today);

    const todayFood = foodEntries.filter(function(entry) {
        return entry.date === today;
    });

    document.getElementById("dashboard-food-count").textContent =
        todayFood.length;

    document.getElementById("dashboard-calories").textContent =
        totals.calories.toFixed(1) + " kcal";

    document.getElementById("dashboard-protein").textContent =
        totals.protein.toFixed(1) + " g";

    document.getElementById("dashboard-fat").textContent =
        totals.fat.toFixed(1) + " g";

    document.getElementById("dashboard-carbs").textContent =
        totals.carbs.toFixed(1) + " g";

    const latestWeight = [...weightEntries].sort(function(a, b) {
        return b.date.localeCompare(a.date);
    })[0];

    document.getElementById("dashboard-weight").textContent =
        latestWeight
            ? Number(latestWeight.weight).toFixed(1) + " kg"
            : "—";
}


// ------------------------------------------
// 16. GROCERY PRICES & BUDGET OPTIMIZER
// ------------------------------------------

async function showProductPrices(productId, productName) {
    const breakdownCard = document.getElementById("store-breakdown-card");
    if (!breakdownCard) return;

    breakdownCard.hidden = false;
    breakdownCard.className = "inline-status info";
    breakdownCard.textContent = `Loading store offers for ${productName}...`;

    try {
        const response = await fetch(`/api/products/${productId}/prices`);
        const prices = await response.json();

        if (!response.ok || !Array.isArray(prices) || prices.length === 0) {
            breakdownCard.textContent = `No store comparison rows found for ${productName}.`;
            return;
        }

        breakdownCard.innerHTML = "";
        const heading = document.createElement("strong");
        heading.textContent = `${productName} — Store Comparison: `;
        breakdownCard.appendChild(heading);

        prices.forEach(function(offer) {
            const pill = document.createElement("span");
            pill.className = "store-pill";
            const unitCost = offer.price_per_kg_or_liter != null
                ? `${Number(offer.price_per_kg_or_liter).toFixed(2)} MDL/kg·L`
                : `${Number(offer.price_mdl).toFixed(2)} MDL`;
            pill.textContent = `${offer.supermarket}: ${Number(offer.price_mdl).toFixed(2)} MDL (${offer.package_quantity}${offer.package_unit}) · ${unitCost} · ${offer.date_collected}`;
            breakdownCard.appendChild(pill);
        });
    } catch (error) {
        console.error("Price breakdown error:", error);
        breakdownCard.className = "inline-status error";
        breakdownCard.textContent = "Could not load store price comparison.";
    }
}

async function loadGroceryProducts(query = "") {
    const tbody = document.getElementById("grocery-table-body");
    if (!tbody) return;

    try {
        const url = query
            ? `/api/products?query=${encodeURIComponent(query)}`
            : "/api/products";
        const response = await fetch(url);
        const products = await response.json();

        tbody.innerHTML = "";

        if (!Array.isArray(products) || products.length === 0) {
            tbody.innerHTML = '<tr><td colspan="6" class="empty-state">No local grocery products matched your filter.</td></tr>';
            return;
        }

        products.forEach(function(product) {
            const tr = document.createElement("tr");

            const tdName = document.createElement("td");
            const strong = document.createElement("strong");
            strong.textContent = product.product_name;
            tdName.appendChild(strong);

            const tdCategory = document.createElement("td");
            tdCategory.textContent = product.category || "—";

            const tdMacros = document.createElement("td");
            tdMacros.textContent = `${Number(product.calories || 0).toFixed(0)} kcal · P ${Number(product.protein_g || 0).toFixed(1)}g · F ${Number(product.fat_g || 0).toFixed(1)}g · C ${Number(product.carbs_g || 0).toFixed(1)}g`;

            const tdPrice = document.createElement("td");
            const badge = document.createElement("span");
            badge.className = "price-badge";
            badge.textContent = product.best_price_per_kg_or_liter != null
                ? `${Number(product.best_price_per_kg_or_liter).toFixed(2)} MDL`
                : "N/A";
            tdPrice.appendChild(badge);

            const tdStore = document.createElement("td");
            tdStore.textContent = product.best_supermarket
                ? `${product.best_supermarket} (${product.offer_count || 1} offers)`
                : "—";

            const tdActions = document.createElement("td");
            const compareBtn = document.createElement("button");
            compareBtn.type = "button";
            compareBtn.className = "table-action-btn";
            compareBtn.textContent = "Stores";
            compareBtn.addEventListener("click", function() {
                showProductPrices(product.id, product.product_name);
            });

            const logBtn = document.createElement("button");
            logBtn.type = "button";
            logBtn.className = "table-action-btn";
            logBtn.style.marginLeft = "6px";
            logBtn.textContent = "Log";
            logBtn.addEventListener("click", function() {
                const foodNav = document.querySelector('.nav-link[data-section="food-diary"]');
                if (foodNav) foodNav.click();
                selectFoodItem({
                    fdc_id: product.usda_fdc_id || `local-${product.id}`,
                    description: product.product_name,
                    calories: product.calories,
                    protein_g: product.protein_g,
                    fat_g: product.fat_g,
                    carbs_g: product.carbs_g,
                    best_price_per_kg_or_liter: product.best_price_per_kg_or_liter,
                    best_supermarket: product.best_supermarket
                });
                const gramsInput = document.getElementById("food-grams");
                if (gramsInput) gramsInput.focus();
            });

            tdActions.appendChild(compareBtn);
            tdActions.appendChild(logBtn);

            tr.appendChild(tdName);
            tr.appendChild(tdCategory);
            tr.appendChild(tdMacros);
            tr.appendChild(tdPrice);
            tr.appendChild(tdStore);
            tr.appendChild(tdActions);

            tbody.appendChild(tr);
        });
    } catch (error) {
        console.error("Failed to load grocery products:", error);
        tbody.innerHTML = '<tr><td colspan="6" class="empty-state">Unable to load supermarket index from server.</td></tr>';
    }
}

async function runBudgetOptimizer() {
    const budget = Number(document.getElementById("opt-budget").value);
    const calories = Number(document.getElementById("opt-calories").value);
    const protein = Number(document.getElementById("opt-protein").value);
    const fat = Number(document.getElementById("opt-fat").value);
    const carbs = Number(document.getElementById("opt-carbs").value);
    const storeModeEl = document.getElementById("opt-store-mode");
    const storeMode = storeModeEl ? storeModeEl.value : "compare";
    const resultsGrid = document.getElementById("optimizer-results");

    if (!Number.isFinite(budget) || budget < 15 || budget > 1000 || !Number.isFinite(calories) || calories < 300 || calories > 6000 || protein < 0 || fat < 0 || carbs < 0) {
        showStatusMessage("optimizer-status", "Please enter valid limits: budget 15–1000 MDL, calories 300–6000 kcal, and non-negative macros.", "error");
        return;
    }

    showStatusMessage("optimizer-status", "Running Cheapest-First Greedy, Nutrient-Aware Greedy, and Beam-Search Dynamic Programming...", "info");

    try {
        const response = await fetch("/api/optimize-plan", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
                budget_mdl: budget,
                calories: calories,
                protein_g: protein,
                fat_g: fat,
                carbs_g: carbs,
                store_mode: storeMode
            })
        });

        const data = await response.json();

        if (!response.ok) {
            showStatusMessage("optimizer-status", data.error || "Optimization failed.", "error");
            return;
        }

        const reduction = Number(data.deviation_reduction_vs_cheapest_pct || 0);
        showStatusMessage(
            "optimizer-status",
            `Evaluated ${data.item_pool_size} local foods. Recommended: ${data.recommended.method_name} (${data.recommended.macro_deviation_pct.toFixed(1)}% macro deviation, ${reduction.toFixed(1)}% improvement vs. Cheapest-First Greedy).`,
            "success"
        );

        resultsGrid.innerHTML = "";
        (data.methods || []).forEach(function(method) {
            const isRecommended = data.recommended && method.method_id === data.recommended.method_id;
            const card = document.createElement("article");
            card.className = isRecommended ? "algo-card recommended" : "algo-card";

            const badge = document.createElement("span");
            badge.className = "algo-badge";
            if (isRecommended) {
                badge.textContent = "RECOMMENDED · BEAM-DP";
            } else if (method.method_id === "single_store_beam_dp") {
                badge.textContent = "SINGLE-STORE OPTION";
            } else {
                badge.textContent = "BASELINE";
            }

            const title = document.createElement("h3");
            title.textContent = method.method_name;

            const transitNote = Number(method.extra_transit_mdl || 0) > 0
                ? `+${Number(method.extra_transit_mdl).toFixed(0)} MDL (${method.store_count} stores)`
                : `${method.store_count || 1} store (0 MDL extra)`;

            const metrics = document.createElement("div");
            metrics.className = "algo-metrics";
            metrics.innerHTML = `
                <div><strong>Food Cost:</strong> ${Number(method.total_cost_mdl).toFixed(2)} / ${Number(method.budget_mdl).toFixed(0)} MDL</div>
                <div><strong>Macro Error:</strong> ${Number(method.macro_deviation_pct).toFixed(1)}%</div>
                <div><strong>Calories:</strong> ${Number(method.totals.calories).toFixed(0)} kcal</div>
                <div><strong>Protein:</strong> ${Number(method.totals.protein_g).toFixed(1)} g</div>
                <div><strong>Fat / Carbs:</strong> ${Number(method.totals.fat_g).toFixed(0)}g / ${Number(method.totals.carbs_g).toFixed(0)}g</div>
                <div><strong>Transit / Speed:</strong> ${transitNote} · ${Number(method.runtime_ms).toFixed(2)} ms</div>
            `;

            const list = document.createElement("ul");
            list.className = "algo-items";
            (method.items || []).forEach(function(item) {
                const li = document.createElement("li");
                li.textContent = `${item.product_name} (${item.grams}g · ${Number(item.cost_mdl).toFixed(2)} MDL at ${item.supermarket})`;
                list.appendChild(li);
            });

            card.appendChild(badge);
            card.appendChild(title);
            card.appendChild(metrics);
            card.appendChild(list);
            resultsGrid.appendChild(card);
        });
    } catch (error) {
        console.error("Optimizer request failed:", error);
        showStatusMessage("optimizer-status", "Could not run the meal optimizer on the server.", "error");
    }
}

const storeModeSelect = document.getElementById("opt-store-mode");
if (storeModeSelect) {
    storeModeSelect.addEventListener("change", runBudgetOptimizer);
}

const filterBtn = document.getElementById("filter-products-btn");
if (filterBtn) {
    filterBtn.addEventListener("click", function() {
        loadGroceryProducts(document.getElementById("product-filter").value.trim());
    });
}
bindEnterKey("product-filter", function() {
    loadGroceryProducts(document.getElementById("product-filter").value.trim());
});

const runOptimizerBtn = document.getElementById("run-optimizer");
if (runOptimizerBtn) {
    runOptimizerBtn.addEventListener("click", runBudgetOptimizer);
}
["opt-budget", "opt-calories", "opt-protein", "opt-fat", "opt-carbs"].forEach(function(id) {
    bindEnterKey(id, runBudgetOptimizer);
});


// ------------------------------------------
// 17. INITIALIZE APPLICATION
// ------------------------------------------

renderFoodDiary();
updateWaterTracker();
renderWeightList();
updateDashboard();
updateNutritionCharts();
updateWeightChart();
updateWeeklyInsights();
loadGroceryProducts();
runBudgetOptimizer();

console.log("NutriTrack is ready!");
