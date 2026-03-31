document.addEventListener('DOMContentLoaded', () => {

    // File upload elements
    const fileUpload = document.getElementById('fileUpload');
    const dropZone = document.getElementById('dropZone');
    const fileInfo = document.getElementById('fileInfo');
    const fileName = document.getElementById('fileName');
    const manualInput = document.getElementById('manualInput');

    // Result elements
    const resultsCard = document.getElementById('resultsCard');
    const casesTableBody = document.getElementById('casesTableBody');
    const generateBtn = document.getElementById('generateBtn');
    const formError = document.getElementById('formError');

    // Make remove file globally accessible
    window.removeFile = function () {
        fileUpload.value = '';
        fileInfo.classList.add('d-none');
        dropZone.style.display = 'block';
    };

    // File selection handler
    fileUpload.addEventListener('change', (e) => {
        if (e.target.files.length > 0) {
            const file = e.target.files[0];
            dropZone.style.display = 'none';
            fileName.textContent = file.name;
            fileInfo.classList.remove('d-none');
            manualInput.placeholder = "File uploaded. Manual input is now optional.";
        }
    });

    document.getElementById('uatForm').addEventListener('submit', async (e) => {
        e.preventDefault();

        formError.style.display = 'none';

        const hasFile = fileUpload.files.length > 0;
        const hasText = manualInput.value.trim().length > 0;

        if (!hasFile && !hasText) {
            formError.textContent = 'Please provide either a document upload OR manual context input.';
            formError.style.display = 'block';
            return;
        }

        const originalBtnHtml = generateBtn.innerHTML;
        generateBtn.innerHTML = '<div class="spinner"></div> Generating...';
        generateBtn.disabled = true;

        try {
            // Build FormData for multipart upload
            const formData = new FormData();

            if (hasFile) {
                formData.append('file', fileUpload.files[0]);
            }
            if (hasText) {
                formData.append('manual_text', manualInput.value.trim());
            }

            const epicId = document.getElementById('epicId').value.trim();
            const storyId = document.getElementById('storyId').value.trim();
            const testCaseId = document.getElementById('testCaseId').value.trim();

            if (epicId) formData.append('epic_id', epicId);
            if (storyId) formData.append('story_id', storyId);
            if (testCaseId) formData.append('test_case_id', testCaseId);

            const response = await AppAPI.uploadRequest('/generate/uat', formData);

            if (response.success && response.testCases) {
                renderTestCases(response.testCases);
                resultsCard.classList.remove('d-none');
                resultsCard.scrollIntoView({ behavior: 'smooth' });
            }

        } catch (error) {
            formError.textContent = error.message || 'Error occurred while generating test cases.';
            formError.style.display = 'block';
        } finally {
            generateBtn.innerHTML = originalBtnHtml;
            generateBtn.disabled = false;
        }
    });

    function renderTestCases(cases) {
        let html = '';
        cases.forEach(tc => {
            let badgeClass = 'badge-medium';
            if (tc.priority === 'High') badgeClass = 'badge-high';
            else if (tc.priority === 'Low') badgeClass = 'badge-low';

            const formatSteps = tc.steps.replace(/\\n|\n/g, '<br>');

            html += `
                <tr>
                    <td><strong>${tc.id}</strong></td>
                    <td>${tc.title}</td>
                    <td class="text-muted" style="font-size: 0.9rem;">${tc.preconditions}</td>
                    <td style="font-size: 0.9rem;">${formatSteps}</td>
                    <td style="font-size: 0.9rem;">${tc.expectedResult}</td>
                    <td><span class="badge ${badgeClass}">${tc.priority}</span></td>
                </tr>
            `;
        });
        casesTableBody.innerHTML = html;
    }
});
