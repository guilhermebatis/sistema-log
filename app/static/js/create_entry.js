document.addEventListener('DOMContentLoaded', () => {
    const totalAmountInput = document.getElementById('financial_entry_total_amount');
    const installmentCountInput = document.getElementById('financial_installment_count');
    const firstDueDateInput = document.getElementById('first_installment_due_date');
    const installmentsContainer = document.getElementById('installments-container');
    const installmentsTotal = document.getElementById('installments-total');
    const installmentsDifference = document.getElementById('installments-difference');

    // Gera vencimentos mensais
    function addMonths(dateString, months) {
        const [year, month, day] = dateString.split('-').map(Number);

        const targetMonth = month - 1 + months;
        const targetYear = year + Math.floor(targetMonth / 12);
        const normalizedMonth = targetMonth % 12;

        const lastDay = new Date(targetYear, normalizedMonth + 1, 0).getDate();
        const finalDay = Math.min(day, lastDay);

        const date = new Date(targetYear, normalizedMonth, finalDay);

        const formattedYear = date.getFullYear();
        const formattedMonth = String(date.getMonth() + 1).padStart(2, '0');
        const formattedDay = String(date.getDate()).padStart(2, '0');

        return `${formattedYear}-${formattedMonth}-${formattedDay}`;
    }

    // Formata valores em reais
    function formatCurrency(valueInCents) {
        return (valueInCents / 100).toLocaleString('pt-BR', {
            style: 'currency',
            currency: 'BRL'
        });
    }

    // Atualiza o resumo financeiro
    function updateInstallmentsSummary() {
        const totalAmount = Math.round(Number(totalAmountInput.value) * 100) || 0;

        const installmentInputs = installmentsContainer.querySelectorAll(
            'input[name="financial_installment_amount"]'
        );

        let installmentsSum = 0;

        installmentInputs.forEach(input => {
            const value = Number(input.value);

            if (input.value.trim() !== '' && Number.isFinite(value)) {
                installmentsSum += Math.round(value * 100);
            }
        });

        const difference = totalAmount - installmentsSum;

        installmentsTotal.textContent = formatCurrency(installmentsSum);

        if (difference === 0 && totalAmount > 0) {
            installmentsDifference.textContent = 'Valores conferem!';
            installmentsDifference.style.color = 'green';
        } else {
            installmentsDifference.textContent =
                `Diferença: ${formatCurrency(difference)}`;

            installmentsDifference.style.color = 'red';
        }
    }

    // Gera as parcelas
    function generateInstallments() {
        const totalAmount = Number(totalAmountInput.value);
        const installmentCount = Number(installmentCountInput.value);
        const firstDueDate = firstDueDateInput.value;

        installmentsContainer.innerHTML = '';

        if (!Number.isFinite(totalAmount) || totalAmount <= 0) {
            updateInstallmentsSummary();
            return;
        }

        if (!Number.isInteger(installmentCount) ||
            installmentCount < 1 ||
            installmentCount > 60) {
            updateInstallmentsSummary();
            return;
        }

        const totalInCents = Math.round(totalAmount * 100);
        const baseAmount = Math.floor(totalInCents / installmentCount);
        const remainder = totalInCents % installmentCount;

        for (let i = 0; i < installmentCount; i++) {
            const installmentCents = baseAmount + (i < remainder ? 1 : 0);
            const installmentAmount = (installmentCents / 100).toFixed(2);

            const installmentElement = document.createElement('div');
            installmentElement.classList.add('installment-item');

            const dueDate = firstDueDate
                ? addMonths(firstDueDate, i)
                : '';

            installmentElement.innerHTML = `
                <h4>Parcela ${i + 1}</h4>

                <div class="field">
                    <label for="installment_amount_${i}">
                        Valor (R$)
                    </label>

                    <input
                        type="number"
                        id="installment_amount_${i}"
                        name="financial_installment_amount"
                        value="${installmentAmount}"
                        min="0.01"
                        step="0.01"
                        required
                    >
                </div>

                <div class="field">
                    <label for="installment_due_date_${i}">
                        Vencimento
                    </label>

                    <input
                        type="date"
                        id="installment_due_date_${i}"
                        name="financial_installment_due_date"
                        value="${dueDate}"
                        required
                    >
                </div>
            `;

            installmentsContainer.appendChild(installmentElement);
        }

        updateInstallmentsSummary();
    }

    // Eventos dos campos principais
    totalAmountInput.addEventListener('input', generateInstallments);
    installmentCountInput.addEventListener('input', generateInstallments);
    firstDueDateInput.addEventListener('change', generateInstallments);

    // Atualiza o resumo quando uma parcela é editada manualmente
    installmentsContainer.addEventListener('input', event => {
        if (event.target.name === 'financial_installment_amount') {
            updateInstallmentsSummary();
        }
    });

    // Inicialização
    generateInstallments();
});
