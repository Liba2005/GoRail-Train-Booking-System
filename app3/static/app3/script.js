
document.addEventListener("DOMContentLoaded", function () {

    const form = document.getElementById("booking-form");
    const container = document.getElementById("passenger-container");
    const addButton = document.getElementById("add-passenger");
    const template = document.getElementById("empty-passenger-form");

    const totalForms = document.getElementById("id_passengers-TOTAL_FORMS");
    const trainSelect = document.getElementById("id_train");
    const fareData = document.getElementById("train-fare-data");

    const passengerCount = document.getElementById("passenger-count");
    const totalFare = document.getElementById("total-fare");
    const summaryMessage = document.getElementById("summary-message");

    if (!form || !container || !addButton || !template || !totalForms) {
        return;
    }


    // GET TRAIN FARE
    function getTrainFare() {

        if (!trainSelect || !trainSelect.value || !fareData) {
            return 0;
        }

        const train = fareData.querySelector(
            '[data-train-id="' + trainSelect.value + '"]'
        );

        return train ? Number(train.dataset.fare) || 0 : 0;
    }


    // UPDATE BOOKING SUMMARY
    function updateSummary() {

        const passengerCards = container.querySelectorAll(".passenger-card");

        let count = 0;

        passengerCards.forEach(function (card) {

            const deleteCheckbox = card.querySelector(
                'input[type="checkbox"][name$="-DELETE"]'
            );

            if (!card.hidden && (!deleteCheckbox || !deleteCheckbox.checked)) {
                count++;
            }
        });

        const fare = getTrainFare();

        if (passengerCount) {
            passengerCount.textContent = "Passengers: " + count;
        }

        if (totalFare) {
            totalFare.textContent = "Total Fare: ₹" + (fare * count);
        }

        if (summaryMessage) {

            if (fare === 0) {
                summaryMessage.textContent =
                    "Select a train to calculate the fare.";
            } else {
                summaryMessage.textContent =
                    "Fare calculated based on the selected train and passenger count.";
            }
        }
    }


    // ADD PASSENGER
    addButton.addEventListener("click", function () {

        const formIndex = Number(totalForms.value);

        const newFormHTML = template.innerHTML.replace(
            /__prefix__/g,
            formIndex
        );

        const wrapper = document.createElement("div");
        wrapper.innerHTML = newFormHTML.trim();

        const newCard = wrapper.firstElementChild;

        if (!newCard) {
            return;
        }

        container.appendChild(newCard);

        totalForms.value = formIndex + 1;

        updatePassengerHeadings();
        updateSummary();
    });


    // REMOVE PASSENGER
    container.addEventListener("click", function (event) {

        if (event.target.classList.contains("remove-passenger")) {

            const card = event.target.closest(".passenger-card");

            if (!card) {
                return;
            }

            const deleteCheckbox = card.querySelector(
                'input[type="checkbox"][name$="-DELETE"]'
            );

            if (deleteCheckbox) {
                deleteCheckbox.checked = true;
            }

            card.hidden = true;

            updatePassengerHeadings();
            updateSummary();
        }
    });


    // UPDATE PASSENGER HEADINGS
    function updatePassengerHeadings() {

        const cards = container.querySelectorAll(".passenger-card");

        let number = 1;

        cards.forEach(function (card) {

            if (card.hidden) {
                return;
            }

            const heading = card.querySelector("h3");

            if (heading) {
                heading.textContent = "Passenger " + number;
            }

            number++;
        });
    }


    // UPDATE FARE WHEN TRAIN CHANGES
    if (trainSelect) {
        trainSelect.addEventListener("change", updateSummary);
    }


    // VALIDATE BOOKING FORM
    form.addEventListener("submit", function (event) {

        const activeCards = Array.from(
            container.querySelectorAll(".passenger-card")
        ).filter(function (card) {

            const deleteCheckbox = card.querySelector(
                'input[type="checkbox"][name$="-DELETE"]'
            );

            return !card.hidden &&
                (!deleteCheckbox || !deleteCheckbox.checked);
        });


        // At least one passenger is required
        if (activeCards.length === 0) {

            alert("Please add at least one passenger.");

            event.preventDefault();
            return;
        }


        // Validate passenger details
        for (const card of activeCards) {

            const name = card.querySelector(
                'input[name$="-passenger_name"]'
            );

            const age = card.querySelector(
                'input[name$="-age"]'
            );

            const gender = card.querySelector(
                'select[name$="-gender"]'
            );

            if (
                !name || !name.value.trim() ||
                !age || !age.value ||
                !gender || !gender.value
            ) {

                alert("Please complete all required passenger details.");

                event.preventDefault();
                return;
            }


            // Validate age
            const passengerAge = Number(age.value);

            if (
                !Number.isInteger(passengerAge) ||
                passengerAge < 1 ||
                passengerAge > 120
            ) {

                alert("Please enter a valid passenger age.");

                event.preventDefault();
                return;
            }
        }

    });


    // INITIAL PAGE SETUP
    updatePassengerHeadings();
    updateSummary();

});
