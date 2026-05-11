<script setup>
import { ref, watch } from "vue";
import { useRouter, useRoute } from "vue-router";
import { useAuthStore } from "@/stores/auth";

const router = useRouter();
const route = useRoute();
const auth = useAuthStore();

const mode = ref(route.query.mode === 'join' ? 'join' : 'create');
const operationName = ref('');
const operationSlug = ref('');
const slugManuallyEdited = ref(false);
const inviteCode = ref(route.query.code || '');
const fullName = ref('');
const email = ref('');
const password = ref('');
const confirmPassword = ref('');
const showPassword = ref(false);
const loading = ref(false);
const error = ref('');
const slugError = ref('');

const SLUG_REGEX = /^[a-z0-9]([a-z0-9-]*[a-z0-9])?$/;

function generateSlug(name) {
    return name.toLowerCase().trim()
        .replace(/[^a-z0-9\s-]/g, '')
        .replace(/[\s_]+/g, '-')
        .replace(/-+/g, '-')
        .replace(/^-+|-+$/g, '');
}

watch(operationName, (val) => {
    if (!slugManuallyEdited.value) operationSlug.value = generateSlug(val);
});

function onSlugInput() {
    slugManuallyEdited.value = true;
    validateSlug();
}

function validateSlug() {
    if (!operationSlug.value) { slugError.value = ''; return false; }
    if (!SLUG_REGEX.test(operationSlug.value)) {
        slugError.value = 'Lowercase letters, numbers, hyphens only — no leading/trailing hyphens (e.g. "my-farm")';
        return false;
    }
    slugError.value = '';
    return true;
}

function switchMode(newMode) {
    mode.value = newMode;
    error.value = '';
    slugError.value = '';
    router.replace({ query: { ...route.query, mode: newMode === 'create' ? undefined : 'join' } });
}

async function handleCreateOperation() {
    error.value = '';
    if (!validateSlug()) return;
    if (password.value !== confirmPassword.value) { error.value = 'Passwords do not match'; return; }
    if (password.value.length < 8) { error.value = 'Password must be at least 8 characters'; return; }
    loading.value = true;
    try {
        await auth.register({
            operation_name: operationName.value,
            operation_slug: operationSlug.value,
            full_name: fullName.value,
            email: email.value,
            password: password.value,
        });
        router.push({ name: 'login', query: { registered: '1' } });
    } catch (e) {
        error.value = e.response?.data?.detail || e.message || 'Registration failed';
    } finally {
        loading.value = false;
    }
}

async function handleJoinOperation() {
    error.value = '';
    if (password.value !== confirmPassword.value) { error.value = 'Passwords do not match'; return; }
    if (password.value.length < 8) { error.value = 'Password must be at least 8 characters'; return; }
    if (!inviteCode.value.trim()) { error.value = 'Invite code is required'; return; }
    loading.value = true;
    try {
        await auth.joinOperation({
            invite_code: inviteCode.value.trim(),
            full_name: fullName.value,
            email: email.value,
            password: password.value,
        });
        router.push({ name: 'login', query: { pending: '1' } });
    } catch (e) {
        error.value = e.response?.data?.detail || e.message || 'Join failed';
    } finally {
        loading.value = false;
    }
}
</script>

<template>
    <div class="auth-page">
        <div class="auth-bg"></div>
        <div class="container position-relative">
            <div class="row auth-row align-items-center justify-content-center">
                <div class="col-sm-10 col-md-7 col-lg-5 col-xl-4">
                    <div class="auth-card animate-fade-in-up">
                        <!-- Header -->
                        <div class="auth-header text-center">
                            <RouterLink
                                to="/"
                                class="auth-brand d-inline-flex align-items-center gap-2 mb-4 text-decoration-none"
                            >
                                <span class="brand-icon">
                                    <i class="bi bi-tree"></i>
                                </span>
                                <span class="brand-text">AgriFlow</span>
                            </RouterLink>
                            <h2 class="auth-title">
                                {{ mode === 'create' ? 'Create your operation' : 'Join an operation' }}
                            </h2>
                            <p class="auth-subtitle">
                                {{ mode === 'create'
                                    ? 'Set up your farm or processing unit'
                                    : 'Your request will be reviewed by the operation admin' }}
                            </p>
                        </div>

                        <!-- Error -->
                        <div
                            v-if="error"
                            class="alert alert-danger d-flex align-items-center gap-2 py-2 animate-fade-in"
                            role="alert"
                        >
                            <i class="bi bi-exclamation-circle"></i>
                            <span class="small">{{ error }}</span>
                        </div>

                        <!-- Create Operation Form -->
                        <form
                            v-if="mode === 'create'"
                            @submit.prevent="handleCreateOperation"
                            class="auth-form"
                        >
                            <div class="mb-3">
                                <label for="operationName" class="form-label">Operation name</label>
                                <div class="input-group">
                                    <span class="input-group-text input-icon">
                                        <i class="bi bi-building"></i>
                                    </span>
                                    <input
                                        id="operationName"
                                        v-model="operationName"
                                        type="text"
                                        class="form-control"
                                        placeholder="Green Valley Farm"
                                        required
                                        autocomplete="organization"
                                    />
                                </div>
                            </div>

                            <div class="mb-3">
                                <label for="operationSlug" class="form-label">Operation URL slug</label>
                                <div class="input-group">
                                    <span class="input-group-text input-icon">
                                        <i class="bi bi-link-45deg"></i>
                                    </span>
                                    <input
                                        id="operationSlug"
                                        v-model="operationSlug"
                                        type="text"
                                        class="form-control"
                                        :class="{ 'is-invalid': slugError }"
                                        placeholder="green-valley-farm"
                                        required
                                        autocomplete="off"
                                        @input="onSlugInput"
                                    />
                                </div>
                                <div v-if="slugError" class="slug-error-msg">{{ slugError }}</div>
                                <div v-else class="slug-hint">Lowercase letters, numbers, and hyphens only</div>
                            </div>

                            <div class="mb-3">
                                <label for="fullNameCreate" class="form-label">Full name</label>
                                <div class="input-group">
                                    <span class="input-group-text input-icon">
                                        <i class="bi bi-person"></i>
                                    </span>
                                    <input
                                        id="fullNameCreate"
                                        v-model="fullName"
                                        type="text"
                                        class="form-control"
                                        placeholder="John Doe"
                                        required
                                        autocomplete="name"
                                    />
                                </div>
                            </div>

                            <div class="mb-3">
                                <label for="emailCreate" class="form-label">Email address</label>
                                <div class="input-group">
                                    <span class="input-group-text input-icon">
                                        <i class="bi bi-envelope"></i>
                                    </span>
                                    <input
                                        id="emailCreate"
                                        v-model="email"
                                        type="email"
                                        class="form-control"
                                        placeholder="you@example.com"
                                        required
                                        autocomplete="email"
                                    />
                                </div>
                            </div>

                            <div class="mb-3">
                                <label for="passwordCreate" class="form-label">Password</label>
                                <div class="input-group">
                                    <span class="input-group-text input-icon">
                                        <i class="bi bi-lock"></i>
                                    </span>
                                    <input
                                        id="passwordCreate"
                                        v-model="password"
                                        :type="showPassword ? 'text' : 'password'"
                                        class="form-control"
                                        placeholder="At least 8 characters"
                                        required
                                        autocomplete="new-password"
                                    />
                                    <button
                                        type="button"
                                        class="input-group-text input-icon toggle-pw"
                                        @click="showPassword = !showPassword"
                                        tabindex="-1"
                                    >
                                        <i class="bi" :class="showPassword ? 'bi-eye-slash' : 'bi-eye'"></i>
                                    </button>
                                </div>
                            </div>

                            <div class="mb-4">
                                <label for="confirmPasswordCreate" class="form-label">Confirm password</label>
                                <div class="input-group">
                                    <span class="input-group-text input-icon">
                                        <i class="bi bi-shield-check"></i>
                                    </span>
                                    <input
                                        id="confirmPasswordCreate"
                                        v-model="confirmPassword"
                                        :type="showPassword ? 'text' : 'password'"
                                        class="form-control"
                                        placeholder="Repeat your password"
                                        required
                                        autocomplete="new-password"
                                    />
                                </div>
                            </div>

                            <button
                                type="submit"
                                class="btn btn-moss w-100 py-2 rounded-pill"
                                :disabled="loading"
                            >
                                <span v-if="loading" class="spinner-border spinner-border-sm me-2"></span>
                                {{ loading ? 'Creating...' : 'Create operation' }}
                            </button>
                        </form>

                        <!-- Join Operation Form -->
                        <form
                            v-else
                            @submit.prevent="handleJoinOperation"
                            class="auth-form"
                        >
                            <div class="mb-3">
                                <label for="inviteCode" class="form-label">Invite code</label>
                                <div class="input-group">
                                    <span class="input-group-text input-icon">
                                        <i class="bi bi-key"></i>
                                    </span>
                                    <input
                                        id="inviteCode"
                                        v-model="inviteCode"
                                        type="text"
                                        class="form-control"
                                        placeholder="Enter invite code"
                                        required
                                        autocomplete="off"
                                    />
                                </div>
                            </div>

                            <div class="mb-3">
                                <label for="fullNameJoin" class="form-label">Full name</label>
                                <div class="input-group">
                                    <span class="input-group-text input-icon">
                                        <i class="bi bi-person"></i>
                                    </span>
                                    <input
                                        id="fullNameJoin"
                                        v-model="fullName"
                                        type="text"
                                        class="form-control"
                                        placeholder="John Doe"
                                        required
                                        autocomplete="name"
                                    />
                                </div>
                            </div>

                            <div class="mb-3">
                                <label for="emailJoin" class="form-label">Email address</label>
                                <div class="input-group">
                                    <span class="input-group-text input-icon">
                                        <i class="bi bi-envelope"></i>
                                    </span>
                                    <input
                                        id="emailJoin"
                                        v-model="email"
                                        type="email"
                                        class="form-control"
                                        placeholder="you@example.com"
                                        required
                                        autocomplete="email"
                                    />
                                </div>
                            </div>

                            <div class="mb-3">
                                <label for="passwordJoin" class="form-label">Password</label>
                                <div class="input-group">
                                    <span class="input-group-text input-icon">
                                        <i class="bi bi-lock"></i>
                                    </span>
                                    <input
                                        id="passwordJoin"
                                        v-model="password"
                                        :type="showPassword ? 'text' : 'password'"
                                        class="form-control"
                                        placeholder="At least 8 characters"
                                        required
                                        autocomplete="new-password"
                                    />
                                    <button
                                        type="button"
                                        class="input-group-text input-icon toggle-pw"
                                        @click="showPassword = !showPassword"
                                        tabindex="-1"
                                    >
                                        <i class="bi" :class="showPassword ? 'bi-eye-slash' : 'bi-eye'"></i>
                                    </button>
                                </div>
                            </div>

                            <div class="mb-4">
                                <label for="confirmPasswordJoin" class="form-label">Confirm password</label>
                                <div class="input-group">
                                    <span class="input-group-text input-icon">
                                        <i class="bi bi-shield-check"></i>
                                    </span>
                                    <input
                                        id="confirmPasswordJoin"
                                        v-model="confirmPassword"
                                        :type="showPassword ? 'text' : 'password'"
                                        class="form-control"
                                        placeholder="Repeat your password"
                                        required
                                        autocomplete="new-password"
                                    />
                                </div>
                            </div>

                            <button
                                type="submit"
                                class="btn btn-moss w-100 py-2 rounded-pill"
                                :disabled="loading"
                            >
                                <span v-if="loading" class="spinner-border spinner-border-sm me-2"></span>
                                {{ loading ? 'Joining...' : 'Join operation' }}
                            </button>
                        </form>

                        <!-- Footer -->
                        <div class="auth-footer text-center">
                            <a
                                v-if="mode === 'create'"
                                href="#"
                                class="mode-switch-link"
                                @click.prevent="switchMode('join')"
                            >Have an invite code? Join an existing team →</a>
                            <a
                                v-else
                                href="#"
                                class="mode-switch-link"
                                @click.prevent="switchMode('create')"
                            >Create a new operation →</a>

                            <span class="text-secondary small">Already have an account?</span>
                            <RouterLink to="/login" class="ms-1 small fw-semibold">Sign in</RouterLink>
                        </div>
                    </div>
                </div>
            </div>
        </div>
    </div>
</template>

<style scoped>
.auth-page {
    position: relative;
    min-height: calc(100vh - var(--navbar-height));
    min-height: calc(100dvh - var(--navbar-height));
}

.auth-row {
    min-height: calc(100vh - var(--navbar-height));
    min-height: calc(100dvh - var(--navbar-height));
}

.auth-bg {
    position: fixed;
    inset: 0;
    background:
        radial-gradient(
            ellipse 60% 50% at 80% 30%,
            rgba(74, 103, 65, 0.06) 0%,
            transparent 50%
        ),
        radial-gradient(
            ellipse 50% 40% at 20% 70%,
            rgba(196, 163, 90, 0.04) 0%,
            transparent 50%
        );
    pointer-events: none;
}

.auth-card {
    background: var(--bg-card);
    border: 1px solid var(--border-light);
    border-radius: 18px;
    padding: 36px 36px;
    box-shadow: var(--shadow-md);
}

.auth-header {
    margin-bottom: 24px;
}

.brand-icon {
    width: 36px;
    height: 36px;
    background: var(--moss);
    color: white;
    border-radius: 9px;
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 1.05rem;
}

.brand-text {
    font-family: var(--font-display);
    font-size: 1.25rem;
    color: var(--loam);
}

.auth-title {
    font-family: var(--font-display);
    font-size: 1.6rem;
    margin-bottom: 6px;
}

.auth-subtitle {
    color: var(--text-secondary);
    font-size: 0.9rem;
    margin-bottom: 0;
}

.auth-form {
    margin-bottom: 20px;
}

.input-icon {
    background: var(--white);
    border: 1.5px solid var(--border);
    border-right: none;
    color: var(--sage);
    font-size: 0.95rem;
}

.input-icon:last-child,
.toggle-pw {
    border-right: 1.5px solid var(--border);
    border-left: none;
    cursor: pointer;
}

.input-group .form-control {
    border-left: none;
    border-right: none;
}

.input-group .form-control:focus {
    box-shadow: none;
}

.input-group:focus-within .input-icon,
.input-group:focus-within .form-control {
    border-color: var(--sage);
}

.input-group:focus-within .input-icon {
    color: var(--moss);
}

.auth-footer {
    padding-top: 16px;
    border-top: 1px solid var(--border-light);
}

.auth-footer a {
    color: var(--moss);
}

.auth-footer a:hover {
    color: var(--moss-light);
}

.alert-danger {
    background: var(--sienna-faded);
    border: 1px solid rgba(181, 105, 77, 0.2);
    color: var(--sienna);
    border-radius: 10px;
}

.slug-hint {
    font-size: 0.75rem;
    color: var(--text-secondary);
    margin-top: 4px;
}

.slug-error-msg {
    font-size: 0.75rem;
    color: var(--sienna);
    margin-top: 4px;
}

.mode-switch-link {
    display: block;
    font-size: 0.82rem;
    font-weight: 500;
    color: var(--sienna);
    text-decoration: none;
    margin-bottom: 10px;
    text-align: center;
}

.mode-switch-link:hover {
    color: var(--sienna-light, var(--sienna));
    opacity: 0.85;
}

@media (max-width: 575.98px) {
    .auth-card {
        padding: 28px 20px;
        border-radius: 14px;
    }

    .auth-title {
        font-size: 1.35rem;
    }

    .auth-header {
        margin-bottom: 20px;
    }
}
</style>
