
document.addEventListener('DOMContentLoaded', () => {
    const totalAmountInput = document.getElementById('financial_entry_total_amount');
    const installmentsContainer = document.getElementById('installments-container');
    const installmentsTotal = document.getElementById('installments-total');
    const installmentsDifference = document.getElementById('installments-difference');
    const addInstallmentButton = document.getElementById('add-installment');
    const updateForm = document.getElementById('update-entry-form');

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

    // Cria uma nova parcela
    function addInstallment() {
        const installmentCount = installmentsContainer.querySelectorAll(
            '.installment-item'
        ).length;

        if (installmentCount >= 60) {
            alert('O limite é de 60 parcelas.');
            return;
        }

        const installmentElement = document.createElement('div');
        installmentElement.classList.add('installment-item');

        installmentElement.innerHTML = `
            <h4>Nova parcela</h4>

            <input
                type="hidden"
                name="financial_installment_id"
                value=""
            >

            <div class="field">
                <label>Valor (R$)</label>

                <input
                    type="number"
                    name="financial_installment_amount"
                    min="0.01"
                    step="0.01"
                    placeholder="0,00"
                    required
                >
            </div>

            <div class="field">
                <label>Vencimento</label>

                <input
                    type="date"
                    name="financial_installment_due_date"
                    required
                >
            </div>

            <button type="button" class="cancel remove-installment">
                Remover parcela
            </button>
        `;

        installmentsContainer.appendChild(installmentElement);

        updateInstallmentsSummary();
    }

    // Remove uma parcela
    function removeInstallment(button) {
        const installmentElement = button.closest('.installment-item');

        if (!installmentElement) {
            return;
        }

        if (installmentElement.dataset.status === 'PAID') {
            alert('Não é possível remover uma parcela paga.');
            return;
        }

        installmentElement.remove();

        updateInstallmentsSummary();
    }

    // Eventos do formulário
    addInstallmentButton.addEventListener('click', addInstallment);

    installmentsContainer.addEventListener('click', event => {
        if (event.target.classList.contains('remove-installment')) {
            removeInstallment(event.target);
        }
    });

    installmentsContainer.addEventListener('input', event => {
        if (event.target.name === 'financial_installment_amount') {
            updateInstallmentsSummary();
        }
    });

    totalAmountInput.addEventListener('input', updateInstallmentsSummary);

    updateForm.addEventListener('submit', event => {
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

        if (totalAmount !== installmentsSum) {
            event.preventDefault();
            alert('A soma das parcelas deve ser igual ao valor total da conta.');
        }
    });

    // Inicialização
    updateInstallmentsSummary();
});
