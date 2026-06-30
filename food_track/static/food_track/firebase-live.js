function initFirebaseRealtime() {
    if (!window.firebaseConfig || !window.firebaseConfig.apiKey) {
        console.warn('Firebase config not available; realtime updates are disabled.');
        return null;
    }
    if (window._firebaseRealtimeInitialized) {
        return window._firebaseRealtimeDatabase;
    }
    window._firebaseRealtimeInitialized = true;
    firebase.initializeApp(window.firebaseConfig);
    window._firebaseRealtimeDatabase = firebase.database();
    return window._firebaseRealtimeDatabase;
}

function getFirebaseUserPath() {
    if (!window.firebaseUserId || !window.firebaseCurrentDate) {
        return null;
    }
    return `users/${window.firebaseUserId}/food_records/${window.firebaseCurrentDate}`;
}

function getFirebaseRecordsRef() {
    const db = initFirebaseRealtime();
    const path = getFirebaseUserPath();
    return db && path ? db.ref(path) : null;
}

function normalizeSearchTerm(value) {
    return (value || '').trim().toLowerCase();
}

function debounce(fn, wait = 200) {
    let timeout;
    return function (...args) {
        clearTimeout(timeout);
        timeout = setTimeout(() => fn.apply(this, args), wait);
    };
}

function formatNutritionValue(value) {
    const num = Number(value);
    return Number.isFinite(num) ? Math.round(num * 10) / 10 : '';
}

function renderFoodSearchResults(items, query) {
    const results = document.getElementById('foodSearchResults');
    const status = document.getElementById('foodSearchStatus');
    if (!results || !status) return;
    results.innerHTML = '';
    if (!query) {
        status.textContent = 'Type to search your recent food entries.';
        return;
    }
    if (!items.length) {
        status.textContent = `No foods found for "${query}".`;
        return;
    }
    status.textContent = `${items.length} result${items.length === 1 ? '' : 's'} found.`;
    items.slice(0, 12).forEach(item => {
        const btn = document.createElement('button');
        btn.type = 'button';
        btn.textContent = `${item.name || item.food_name || 'Food'} — ${item.calories || 0} kcal`;
        btn.addEventListener('click', () => selectFoodDatabaseItem(item));
        results.appendChild(btn);
    });
}

function filterFoodSearch(query) {
    const normalized = normalizeSearchTerm(query);
    const status = document.getElementById('foodSearchStatus');
    const results = document.getElementById('foodSearchResults');
    if (!results || !status) return;
    if (!normalized) {
        renderFoodSearchResults([], normalized);
        return;
    }
    const records = window._firebaseLocalRecords || {};
    const matches = Object.values(records)
        .filter(item => {
            const name = (item.name || '').toLowerCase();
            return name.includes(normalized);
        })
        .sort((a, b) => {
            if (a.name && b.name) {
                return a.name.localeCompare(b.name);
            }
            return 0;
        });
    renderFoodSearchResults(matches, normalized);
}

function selectFoodDatabaseItem(food) {
    const form = document.getElementById('foodEntryForm');
    if (!form || !food) return;
    window._selectedFoodDatabaseItem = food;
    document.getElementById('foodDatabaseId').value = food.food_database_id || '';
    form.name.value = food.name || food.food_name || '';
    form.calories.value = formatNutritionValue(food.calories);
    form.protein.value = formatNutritionValue(food.protein);
    form.carbs.value = formatNutritionValue(food.carbs);
    form.fats.value = formatNutritionValue(food.fats);
    const preview = document.getElementById('protein-preview');
    if (preview) {
        preview.textContent = food.protein != null ? `Estimated protein: ${formatNutritionValue(food.protein)} g` : '';
    }
    const searchInput = document.getElementById('foodSearchInput');
    if (searchInput) {
        searchInput.value = food.food_name || '';
    }
    const submitButton = document.getElementById('recordSubmitButton');
    if (submitButton) {
        submitButton.textContent = 'Add Record';
    }
}

function updateSelectedFoodNutrition() {
    const food = window._selectedFoodDatabaseItem;
    if (!food) {
        return;
    }
    document.getElementById('calories').value = formatNutritionValue(food.calories);
    document.getElementById('proteinInput').value = formatNutritionValue(food.protein);
    document.getElementById('carbsInput').value = formatNutritionValue(food.carbs);
    document.getElementById('fatsInput').value = formatNutritionValue(food.fats);
}

function showFirebaseMessage(message, isError = false) {
    const alertEl = document.getElementById('firebaseFormMessage');
    if (!alertEl) return;
    alertEl.textContent = message;
    alertEl.style.color = isError ? '#f87171' : '#a5f3fc';
    alertEl.style.opacity = '1';
    if (!isError) {
        setTimeout(() => { alertEl.style.opacity = '0'; }, 4500);
    }
}

function clearFirebaseMessage() {
    const alertEl = document.getElementById('firebaseFormMessage');
    if (alertEl) {
        alertEl.textContent = '';
        alertEl.style.opacity = '0';
    }
}

function parseCalories(value) {
    const calories = Number(value);
    return Number.isFinite(calories) ? Math.round(calories) : NaN;
}

function parsePositiveInt(value) {
    if (value === undefined || value === null || value === '') {
        return null;
    }
    const parsed = Number(value);
    if (!Number.isFinite(parsed) || parsed < 0) {
        return null;
    }
    return Math.round(parsed);
}

function computeProteinEstimate(name, calories, weightGrams) {
    const foodMap = {
        'chicken breast': 31.0,
        'chicken': 31.0,
        'egg': 13.0,
        'beef': 26.0,
        'salmon': 20.0,
        'tofu': 8.0,
        'lentil': 9.0,
        'beans': 9.0,
        'rice': 2.7,
        'milk': 3.4,
        'cheese': 25.0,
        'yogurt': 10.0,
    };
    let estimate = null;
    if (weightGrams) {
        const normalized = (name || '').toLowerCase();
        let pp100 = 10.0;
        Object.keys(foodMap).some(key => {
            if (normalized.includes(key)) {
                pp100 = foodMap[key];
                return true;
            }
            return false;
        });
        estimate = Math.round((weightGrams * pp100 / 100.0) * 10) / 10;
    } else if (!Number.isNaN(calories) && calories > 0) {
        estimate = Math.round((calories * 0.20 / 4.0) * 10) / 10;
    }
    return estimate;
}

function formatRecordRow(key, record) {
    const tr = document.createElement('tr');
    tr.dataset.recordKey = key;

    const calories = Number(record.calories) || 0;
    const weight = record.weight_grams != null ? record.weight_grams : '—';
    const amount = record.amount || '—';
    const protein = record.protein_estimated != null ? record.protein_estimated : '—';

    tr.innerHTML = `
        <td>${escapeText(record.name)}</td>
        <td>${calories} kcal</td>
        <td>${escapeText(amount)}</td>
        <td>${escapeText(weight)}</td>
        <td>${escapeText(protein)}</td>
        <td>
            <button type="button" class="small-btn" data-action="edit" data-record-key="${key}">Edit</button>
            <button type="button" class="small-btn" data-action="delete" data-record-key="${key}" style="margin-left:6px;background:#ef4444;">Delete</button>
        </td>
    `;
    return tr;
}

function escapeText(value) {
    const text = value === null || value === undefined ? '' : String(value);
    return text.replace(/[&<>"]+/g, function (match) {
        return ({
            '&': '&amp;',
            '<': '&lt;',
            '>': '&gt;',
            '"': '&quot;',
        })[match];
    });
}

function updateSummaryDisplay(totalCalories) {
    const caloriesToday = document.getElementById('caloriesToday');
    const remainingCalories = document.getElementById('remainingCalories');
    if (caloriesToday) {
        caloriesToday.textContent = `${totalCalories} kcal`;
    }
    if (remainingCalories) {
        const remaining = (window.caloriesTarget || 0) - totalCalories;
        const remainingValue = Number.isFinite(remaining) ? remaining : 0;
        remainingCalories.textContent = `Remaining: ${remainingValue} kcal`;
    }
}

function updateDashboardDisplay(totalCalories) {
    const remaining = (window.caloriesTarget || 0) - totalCalories;
    const remainingValue = Number.isFinite(remaining) ? remaining : 0;
    const remainingEl = document.getElementById('dashboardCaloriesRemaining');
    const consumedEl = document.getElementById('dashboardCaloriesConsumed');
    if (remainingEl) {
        remainingEl.textContent = `${remainingValue} kcal`;
    }
    if (consumedEl) {
        consumedEl.textContent = `${totalCalories}`;
    }
}

function renderRecords(records) {
    const recordBody = document.getElementById('record-list');
    const emptyMessage = document.getElementById('noRecordsMessage');
    const tableContainer = document.getElementById('recordsTableContainer');
    if (!recordBody || !tableContainer) return;

    recordBody.innerHTML = '';
    const keys = Object.keys(records || {});
    if (!keys.length) {
        tableContainer.style.display = 'none';
        if (emptyMessage) emptyMessage.style.display = 'block';
        return;
    }

    tableContainer.style.display = 'table';
    if (emptyMessage) emptyMessage.style.display = 'none';

    keys.sort((a, b) => {
        const left = records[a].created_at || '';
        const right = records[b].created_at || '';
        return right.localeCompare(left);
    }).forEach(key => {
        const row = formatRecordRow(key, records[key]);
        recordBody.appendChild(row);
    });
}

function computeTotalCalories(records) {
    return Object.values(records || {}).reduce((sum, entry) => {
        const calories = Number(entry.calories);
        return sum + (Number.isFinite(calories) ? calories : 0);
    }, 0);
}

function getCsrfToken() {
    const tokenInput = document.querySelector('[name=csrfmiddlewaretoken]');
    return tokenInput ? tokenInput.value : '';
}

function buildDeleteUrl(key) {
    let basePath = window.location.pathname;
    if (!basePath.endsWith('/')) {
        basePath += '/';
    }
    return `${basePath}${key}/delete/`;
}

function buildSaveUrl() {
    let basePath = window.location.pathname;
    if (!basePath.endsWith('/')) {
        basePath += '/';
    }
    return `${basePath}save/`;
}

function buildUpdateUrl(key) {
    let basePath = window.location.pathname;
    if (!basePath.endsWith('/')) {
        basePath += '/';
    }
    return `${basePath}${key}/edit/`;
}

async function postServerRecord(url, data) {
    const csrfToken = getCsrfToken();
    const body = new URLSearchParams();
    Object.entries(data).forEach(([key, value]) => {
        if (value !== undefined && value !== null) {
            body.append(key, String(value));
        }
    });
    const response = await fetch(url, {
        method: 'POST',
        headers: {
            'X-CSRFToken': csrfToken,
            'X-Requested-With': 'XMLHttpRequest',
        },
        body,
    });
    if (!response.ok) {
        throw new Error(`Server save failed: ${response.status}`);
    }
    return response.json();
}

function updateTableRow(key, record) {
    const row = document.querySelector(`tr[data-record-key="${key}"]`);
    if (!row) return;
    const cells = row.querySelectorAll('td');
    if (cells.length < 5) return;
    cells[0].textContent = record.name || '';
    cells[1].textContent = `${record.calories || 0} kcal`;
    cells[2].textContent = record.amount || '—';
    cells[3].textContent = record.weight_grams != null ? record.weight_grams : '—';
    cells[4].textContent = record.protein_estimated != null ? record.protein_estimated : '—';
}

function parseRowData(key) {
    const row = document.querySelector(`tr[data-record-key="${key}"]`);
    if (!row) return null;
    const cells = row.querySelectorAll('td');
    if (cells.length < 5) return null;
    const caloriesText = (cells[1].textContent || '').replace(/kcal/i, '').trim();
    const weightText = (cells[3].textContent || '').replace(/[^0-9]/g, '').trim();
    const proteinText = (cells[4].textContent || '').replace(/[^0-9.]/g, '').trim();
    return {
        name: (cells[0].textContent || '').trim(),
        calories: Number.isFinite(Number(caloriesText)) ? Number(caloriesText) : '',
        amount: (cells[2].textContent || '').trim() === '—' ? '' : (cells[2].textContent || '').trim(),
        weight_grams: Number.isFinite(Number(weightText)) ? Number(weightText) : '',
        protein_estimated: Number.isFinite(Number(proteinText)) ? Number(proteinText) : '',
    };
}

function attachListListeners() {
    const recordBody = document.getElementById('record-list');
    if (!recordBody) return;
    recordBody.addEventListener('click', async function (event) {
        const button = event.target.closest('button');
        if (!button || !button.dataset.action) return;
        const action = button.dataset.action;
        const key = button.dataset.recordKey;
        if (!key) return;

        if (action === 'edit') {
            loadRecordForEdit(key);
            return;
        }
        if (action === 'delete') {
            await deleteRecordFromServer(key);
            return;
        }
    });
}

function loadRecordForEdit(key) {
    let record = window._firebaseLocalRecords && window._firebaseLocalRecords[key];
    if (!record) {
        record = parseRowData(key);
    }
    if (!record) {
        showFirebaseMessage('Unable to load record for editing.', true);
        return;
    }
    const form = document.getElementById('foodEntryForm');
    if (!form) return;
    form.name.value = record.name || '';
    form.calories.value = record.calories != null ? record.calories : '';
    form.amount.value = record.amount || '';
    form.weight_grams.value = record.weight_grams != null ? record.weight_grams : '';
    form.protein.value = record.protein != null ? record.protein : record.protein_estimated || '';
    form.carbs.value = record.carbs != null ? record.carbs : '';
    form.fats.value = record.fats != null ? record.fats : '';
    form.foodDatabaseId.value = record.food_database_id || '';
    form.recordKey.value = key;
    window._selectedFoodDatabaseItem = null;
    const preview = document.getElementById('protein-preview');
    if (preview) {
        preview.textContent = record.protein_estimated != null ? `Estimated protein: ${record.protein_estimated} g` : '';
    }
    const submitButton = document.getElementById('recordSubmitButton');
    if (submitButton) {
        submitButton.textContent = 'Save changes';
    }
    form.name.focus();
}

function showDeleteConfirmationModal(key) {
    return new Promise((resolve) => {
        // Create overlay
        const overlay = document.createElement('div');
        overlay.id = 'deleteConfirmationOverlay';
        overlay.style.cssText = `
            position: fixed;
            top: 0;
            left: 0;
            right: 0;
            bottom: 0;
            background: rgba(0, 0, 0, 0.7);
            display: flex;
            align-items: center;
            justify-content: center;
            z-index: 10000;
        `;

        // Create modal card
        const modal = document.createElement('div');
        modal.style.cssText = `
            background: rgba(17, 24, 39, 0.98);
            border: 1px solid rgba(255, 255, 255, 0.08);
            border-radius: 20px;
            padding: 32px;
            max-width: 420px;
            width: 90%;
            box-shadow: 0 22px 48px rgba(0, 0, 0, 0.5);
        `;

        // Create title
        const title = document.createElement('h2');
        title.textContent = 'Delete Food Entry?';
        title.style.cssText = `
            margin: 0 0 12px 0;
            font-size: 1.3rem;
            font-weight: 800;
            color: #f8fafc;
            letter-spacing: -0.02em;
        `;
        modal.appendChild(title);

        // Create description
        const description = document.createElement('p');
        description.textContent = 'This food record will be permanently removed. This action cannot be undone.';
        description.style.cssText = `
            margin: 0 0 24px 0;
            font-size: 0.95rem;
            color: #cbd5e1;
            line-height: 1.5;
        `;
        modal.appendChild(description);

        // Create button container
        const buttonContainer = document.createElement('div');
        buttonContainer.style.cssText = `
            display: flex;
            gap: 12px;
            justify-content: flex-end;
        `;

        // Cancel button
        const cancelButton = document.createElement('button');
        cancelButton.textContent = 'Cancel';
        cancelButton.style.cssText = `
            background: #0b1220;
            color: #cbd5e1;
            padding: 12px 20px;
            border-radius: 12px;
            border: 1px solid rgba(148, 163, 184, 0.16);
            font-weight: 700;
            cursor: pointer;
            transition: background 200ms ease;
            font-family: Inter, system-ui, Arial;
            font-size: 0.95rem;
        `;
        cancelButton.addEventListener('mouseover', () => {
            cancelButton.style.background = 'rgba(255, 255, 255, 0.05)';
        });
        cancelButton.addEventListener('mouseout', () => {
            cancelButton.style.background = '#0b1220';
        });
        cancelButton.addEventListener('click', () => {
            overlay.remove();
            resolve(false);
        });
        buttonContainer.appendChild(cancelButton);

        // Delete button
        const deleteButton = document.createElement('button');
        deleteButton.textContent = 'Delete';
        deleteButton.style.cssText = `
            background: linear-gradient(90deg, #ef4444, #dc2626);
            color: #fff;
            padding: 12px 20px;
            border-radius: 12px;
            border: none;
            font-weight: 700;
            cursor: pointer;
            transition: transform 200ms ease;
            font-family: Inter, system-ui, Arial;
            font-size: 0.95rem;
        `;
        deleteButton.addEventListener('mouseover', () => {
            deleteButton.style.transform = 'translateY(-1px)';
        });
        deleteButton.addEventListener('mouseout', () => {
            deleteButton.style.transform = 'translateY(0)';
        });
        deleteButton.addEventListener('click', () => {
            overlay.remove();
            resolve(true);
        });
        buttonContainer.appendChild(deleteButton);

        modal.appendChild(buttonContainer);
        overlay.appendChild(modal);
        document.body.appendChild(overlay);
    });
}

async function deleteRecordFromServer(key) {
    const confirmed = await showDeleteConfirmationModal(key);
    if (!confirmed) {
        return;
    }
    const csrfToken = getCsrfToken();
    const deleteUrl = buildDeleteUrl(key);
    try {
        const response = await fetch(deleteUrl, {
            method: 'POST',
            headers: {
                'X-CSRFToken': csrfToken,
                'Content-Type': 'application/x-www-form-urlencoded',
            },
            body: '',
        });
        if (!response.ok) {
            throw new Error(`Delete failed: ${response.status}`);
        }
        const row = document.querySelector(`tr[data-record-key="${key}"]`);
        if (row) {
            row.remove();
        }
        if (window._firebaseLocalRecords && window._firebaseLocalRecords[key]) {
            delete window._firebaseLocalRecords[key];
            const totalCalories = computeTotalCalories(window._firebaseLocalRecords);
            updateSummaryDisplay(totalCalories);
            updateDashboardDisplay(totalCalories);
            renderRecords(window._firebaseLocalRecords);
        }
        showFirebaseMessage('Food record removed successfully.');
    } catch (error) {
        console.error(error);
        showFirebaseMessage('Could not remove record. Please try again.', true);
    }
}

async function saveFirebaseRecord(event) {
    const form = document.getElementById('foodEntryForm');
    if (!form) return;
    const recordKey = String(form.recordKey.value || '').trim();
    const recordsRef = getFirebaseRecordsRef();
    if (event) {
        if (!recordsRef && !recordKey) {
            return;
        }
        event.preventDefault();
    }
    clearFirebaseMessage();

    const name = String(form.name.value || '').trim();
    const calories = parseCalories(form.calories.value);
    const amount = String(form.amount.value || '').trim();
    const weightGrams = parsePositiveInt(form.weight_grams.value);
    const protein = parseFloat(form.protein.value) || 0;
    const carbs = parseFloat(form.carbs.value) || 0;
    const fats = parseFloat(form.fats.value) || 0;
    const foodDatabaseId = String(form.foodDatabaseId.value || '').trim();

    if (!name) {
        showFirebaseMessage('Food name cannot be empty.', true);
        return;
    }
    if (Number.isNaN(calories)) {
        showFirebaseMessage('Calories must be a valid number.', true);
        return;
    }
    if (calories < 0) {
        showFirebaseMessage('Calories cannot be negative.', true);
        return;
    }
    if (weightGrams !== null && weightGrams < 0) {
        showFirebaseMessage('Weight must be zero or a positive integer.', true);
        return;
    }

    const estimatedProtein = computeProteinEstimate(name, calories, weightGrams);
    const timestamp = new Date().toISOString();

    const payload = {
        name,
        calories,
        amount: amount || '',
        weight_grams: weightGrams,
        protein_estimated: protein || estimatedProtein,
        protein: protein || estimatedProtein,
        carbs,
        fats,
        food_database_id: foodDatabaseId,
        date: window.firebaseCurrentDate,
        updated_at: timestamp,
    };

    const ref = getFirebaseRecordsRef();
    const serverData = {
        name,
        calories,
        amount: amount || '',
        weight_grams: weightGrams,
    };

    try {
        if (recordKey) {
            const updateUrl = buildUpdateUrl(recordKey);
            await postServerRecord(updateUrl, serverData);
        } else if (recordsRef) {
            const saveUrl = buildSaveUrl();
            const result = await postServerRecord(saveUrl, serverData);
            if (result && result.record && result.record.pk) {
                form.recordKey.value = String(result.record.pk);
            }
        }

        if (ref) {
            window._firebaseLocalRecords = window._firebaseLocalRecords || {};
            if (recordKey) {
                const existingRecord = window._firebaseLocalRecords[recordKey];
                payload.created_at = existingRecord ? existingRecord.created_at : timestamp;
                await ref.child(recordKey).set(payload);
                window._firebaseLocalRecords[recordKey] = {...payload};
                showFirebaseMessage('Food record updated successfully.');
            } else {
                payload.created_at = timestamp;
                let newKey = null;
                if (form.recordKey.value) {
                    newKey = String(form.recordKey.value);
                }
                if (!newKey) {
                    const pushedRef = await ref.push(payload);
                    newKey = pushedRef.key || (pushedRef && pushedRef.path && pushedRef.path.o && pushedRef.path.o[0]);
                }
                if (newKey) {
                    await ref.child(newKey).set(payload);
                    window._firebaseLocalRecords[newKey] = {...payload};
                }
                showFirebaseMessage('Food record added successfully.');
            }
        } else if (recordKey) {
            const updatedRecord = {
                name,
                calories,
                amount: amount || '',
                weight_grams: weightGrams,
                protein_estimated: protein || estimatedProtein,
            };
            updateTableRow(recordKey, updatedRecord);
            showFirebaseMessage('Food record updated successfully.');
        } else {
            showFirebaseMessage('Food record saved successfully. Refresh the page to see the new entry.');
        }
        if (ref) {
            const totalCalories = computeTotalCalories(window._firebaseLocalRecords);
            updateSummaryDisplay(totalCalories);
            updateDashboardDisplay(totalCalories);
            renderRecords(window._firebaseLocalRecords);
        }
        form.reset();
        form.recordKey.value = '';
        form.foodDatabaseId.value = '';
        window._selectedFoodDatabaseItem = null;
        const submitButton = document.getElementById('recordSubmitButton');
        if (submitButton) {
            submitButton.textContent = 'Add Record';
        }
        const proteinPreview = document.getElementById('protein-preview');
        if (proteinPreview) {
            proteinPreview.textContent = '';
        }
    } catch (error) {
        console.error(error);
        showFirebaseMessage('Unable to save record. Please try again.', true);
    }
}

function subscribeToRealtimeRecords() {
    const recordsRef = getFirebaseRecordsRef();
    if (!recordsRef) {
        return;
    }
    recordsRef.on('value', function (snapshot) {
        const records = snapshot.val() || {};
        window._firebaseLocalRecords = records;
        const totalCalories = computeTotalCalories(records);
        updateSummaryDisplay(totalCalories);
        updateDashboardDisplay(totalCalories);
        renderRecords(records);
    }, function (error) {
        console.error('Firebase realtime error:', error);
        showFirebaseMessage('Realtime update failed. Data may be stale.', true);
    });
}

function attachFormListeners() {
    const form = document.getElementById('foodEntryForm');
    const searchInput = document.getElementById('foodSearchInput');
    if (form) {
        form.addEventListener('submit', saveFirebaseRecord);
        form.calories.addEventListener('input', () => {
            const calories = parseCalories(form.calories.value);
            const weight = parsePositiveInt(form.weight_grams.value);
            const protein = computeProteinEstimate(form.name.value, calories, weight);
            const preview = document.getElementById('protein-preview');
            if (preview) {
                preview.textContent = protein != null ? `Estimated protein: ${protein} g` : '';
            }
        });
        form.weight_grams.addEventListener('input', () => {
            const calories = parseCalories(form.calories.value);
            const weight = parsePositiveInt(form.weight_grams.value);
            const protein = computeProteinEstimate(form.name.value, calories, weight);
            const preview = document.getElementById('protein-preview');
            if (preview) {
                preview.textContent = protein != null ? `Estimated protein: ${protein} g` : '';
            }
        });
        form.name.addEventListener('input', () => {
            const calories = parseCalories(form.calories.value);
            const weight = parsePositiveInt(form.weight_grams.value);
            const protein = computeProteinEstimate(form.name.value, calories, weight);
            const preview = document.getElementById('protein-preview');
            if (preview) {
                preview.textContent = protein != null ? `Estimated protein: ${protein} g` : '';
            }
        });
    }
    if (searchInput) {
        searchInput.addEventListener('input', debounce(function () {
            filterFoodSearch(searchInput.value);
        }, 180));
    }
}

function initFirebaseLivePage() {
    // Always attach form and list listeners so Edit/Delete work when realtime is disabled.
    attachFormListeners();
    attachListListeners();
    if (!window.firebaseConfig || !window.firebaseUserId || !window.firebaseCurrentDate) {
        return;
    }
    const db = initFirebaseRealtime();
    if (!db) {
        return;
    }
    subscribeToRealtimeRecords();
}

function initFirebaseDashboardPage() {
    if (!window.firebaseConfig || !window.firebaseUserId || !window.firebaseCurrentDate) {
        return;
    }
    const db = initFirebaseRealtime();
    if (!db) {
        return;
    }
    subscribeToRealtimeRecords();
}

document.addEventListener('DOMContentLoaded', function () {
    initFirebaseLivePage();
    initFirebaseDashboardPage();
});
