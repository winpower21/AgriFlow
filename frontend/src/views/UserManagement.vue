<template>
    <div class="user-management">
        <!-- Page Header -->
        <div class="page-header">
            <div>
                <h2 class="page-title">User Management</h2>
                <p class="page-subtitle">
                    <template v-if="activeTab === 'users'">
                        {{ allUsers.length }} registered {{ allUsers.length === 1 ? "user" : "users" }}
                    </template>
                    <template v-else-if="activeTab === 'pending'">
                        {{ pendingUsers.length }} pending {{ pendingUsers.length === 1 ? "request" : "requests" }}
                    </template>
                    <template v-else>
                        {{ invites.length }} {{ invites.length === 1 ? "invite" : "invites" }} generated
                    </template>
                </p>
            </div>
        </div>

        <!-- Tab Bar -->
        <div class="tab-bar animate-fade-in-up animate-delay-1">
            <button class="tab-btn" :class="{ active: activeTab === 'users' }" @click="switchTab('users')">
                <i class="bi bi-people"></i>
                <span class="tab-label">All Users</span>
                <span class="tab-count">{{ allUsers.length }}</span>
            </button>
            <button class="tab-btn" :class="{ active: activeTab === 'pending' }" @click="switchTab('pending')">
                <i class="bi bi-hourglass-split"></i>
                <span class="tab-label">Pending Approvals</span>
                <span class="tab-count" :class="{ 'tab-count-alert': pendingUsers.length > 0 }">{{ pendingUsers.length }}</span>
            </button>
            <button class="tab-btn" :class="{ active: activeTab === 'invites' }" @click="switchTab('invites')">
                <i class="bi bi-envelope-paper"></i>
                <span class="tab-label">Invite Links</span>
                <span class="tab-count">{{ invites.length }}</span>
            </button>
        </div>

        <!-- All Users Tab -->
        <template v-if="activeTab === 'users'">
            <!-- Desktop Table -->
            <div class="table-wrapper d-none d-md-block animate-fade-in-up">
                <div class="table-scroll">
                    <table class="user-table">
                        <thead>
                            <tr>
                                <th>User</th>
                                <th>Email</th>
                                <th>Role</th>
                                <th>Membership</th>
                                <th>Status</th>
                                <th>Verification</th>
                                <th class="th-actions">Actions</th>
                            </tr>
                        </thead>
                        <tbody>
                            <tr
                                v-for="(user, i) in allUsers"
                                :key="user.id"
                                class="user-row"
                                :style="{ animationDelay: `${i * 0.04}s` }"
                            >
                                <td>
                                    <div class="user-identity">
                                        <span class="user-avatar">{{ getInitials(user.full_name) }}</span>
                                        <span class="user-name">{{ user.full_name || "Unnamed" }}</span>
                                    </div>
                                </td>
                                <td class="user-email">{{ user.email }}</td>
                                <td>
                                    <div class="role-chips">
                                        <span
                                            v-for="role in user.roles"
                                            :key="role.id"
                                            class="role-chip"
                                            :class="`role-${role.name}`"
                                        >
                                            {{ capitalize(role.name) }}
                                        </span>
                                        <span v-if="!user.roles?.length" class="role-chip role-none">No role</span>
                                    </div>
                                </td>
                                <td>
                                    <span class="status-chip" :class="membershipChipClass(user.membership_status)">
                                        <i class="bi" :class="membershipChipIcon(user.membership_status)"></i>
                                        {{ capitalize(user.membership_status || 'unknown') }}
                                    </span>
                                </td>
                                <td>
                                    <span class="status-chip" :class="user.is_active ? 'status-active' : 'status-inactive'">
                                        <i class="bi" :class="user.is_active ? 'bi-check-circle-fill' : 'bi-pause-circle-fill'"></i>
                                        {{ user.is_active ? "Active" : "Inactive" }}
                                    </span>
                                </td>
                                <td>
                                    <span class="status-chip" :class="user.is_verified ? 'status-verified' : 'status-unverified'">
                                        <i class="bi" :class="user.is_verified ? 'bi-patch-check-fill' : 'bi-shield-exclamation'"></i>
                                        {{ user.is_verified ? "Verified" : "Unverified" }}
                                    </span>
                                </td>
                                <td>
                                    <div class="action-group">
                                        <button
                                            class="btn-action btn-role"
                                            :disabled="user.roles[0]?.name === 'admin'"
                                            @click="openModal('role', user)"
                                            title="Change role"
                                        >
                                            <i class="bi bi-person-gear"></i>
                                        </button>
                                        <button
                                            class="btn-action btn-verify"
                                            :disabled="user.is_verified"
                                            @click="openModal('verify', user)"
                                            title="Verify user"
                                        >
                                            <i class="bi" :class="user.is_verified ? 'bi-check-circle-fill' : 'bi-x-circle-fill'"></i>
                                        </button>
                                        <button
                                            class="btn-action btn-status"
                                            @click="openModal('status', user)"
                                            :title="user.is_active ? 'Deactivate user' : 'Activate user'"
                                            :disabled="user.roles[0]?.name === 'admin'"
                                        >
                                            <i class="bi" :class="user.is_active ? 'bi-person-slash' : 'bi-person-check'"></i>
                                        </button>
                                        <button
                                            class="btn-action btn-revoke"
                                            @click="openModal('revoke', user)"
                                            title="Revoke access"
                                            :disabled="user.roles[0]?.name === 'admin' || user.membership_status !== 'ACTIVE'"
                                        >
                                            <i class="bi bi-slash-circle"></i>
                                        </button>
                                    </div>
                                </td>
                            </tr>
                        </tbody>
                    </table>
                </div>
                <div v-if="loading" class="empty-state">
                    <i class="bi bi-hourglass-split"></i>
                    <p>Loading users...</p>
                </div>
                <div v-else-if="allUsers.length === 0" class="empty-state">
                    <i class="bi bi-people"></i>
                    <p>No users found</p>
                </div>
            </div>

            <!-- Mobile Cards -->
            <div class="d-md-none">
                <div
                    v-for="(user, i) in allUsers"
                    :key="user.id"
                    class="user-card animate-fade-in-up"
                    :style="{ animationDelay: `${i * 0.06}s` }"
                >
                    <div class="user-card-header">
                        <div class="user-identity">
                            <span class="user-avatar">{{ getInitials(user.full_name) }}</span>
                            <div>
                                <div class="user-name">{{ user.full_name || "Unnamed" }}</div>
                                <div class="user-email">{{ user.email }}</div>
                            </div>
                        </div>
                    </div>
                    <div class="user-card-body">
                        <div class="chip-row">
                            <span v-for="role in user.roles" :key="role.id" class="role-chip" :class="`role-${role.name}`">
                                {{ capitalize(role.name) }}
                            </span>
                            <span v-if="!user.roles?.length" class="role-chip role-none">No role</span>
                            <span class="status-chip" :class="membershipChipClass(user.membership_status)">
                                <i class="bi" :class="membershipChipIcon(user.membership_status)"></i>
                                {{ capitalize(user.membership_status || 'unknown') }}
                            </span>
                            <span class="status-chip" :class="user.is_active ? 'status-active' : 'status-inactive'">
                                <i class="bi" :class="user.is_active ? 'bi-check-circle-fill' : 'bi-pause-circle-fill'"></i>
                                {{ user.is_active ? "Active" : "Inactive" }}
                            </span>
                        </div>
                        <div class="action-group">
                            <button class="btn-action btn-role" :disabled="user.roles[0]?.name === 'admin'" @click="openModal('role', user)">
                                <i class="bi bi-person-gear"></i> Role
                            </button>
                            <button class="btn-action btn-verify" :disabled="user.is_verified" @click="openModal('verify', user)">
                                <i class="bi bi-patch-check"></i> Verify
                            </button>
                            <button class="btn-action btn-status" @click="openModal('status', user)">
                                <i class="bi" :class="user.is_active ? 'bi-person-slash' : 'bi-person-check'"></i>
                                {{ user.is_active ? "Deactivate" : "Activate" }}
                            </button>
                            <button
                                class="btn-action btn-revoke"
                                @click="openModal('revoke', user)"
                                :disabled="user.roles[0]?.name === 'admin' || user.membership_status !== 'ACTIVE'"
                            >
                                <i class="bi bi-slash-circle"></i> Revoke
                            </button>
                        </div>
                    </div>
                </div>
                <div v-if="loading" class="empty-state">
                    <i class="bi bi-hourglass-split"></i>
                    <p>Loading users...</p>
                </div>
                <div v-else-if="allUsers.length === 0" class="empty-state">
                    <i class="bi bi-people"></i>
                    <p>No users found</p>
                </div>
            </div>
        </template>

        <!-- Pending Approvals Tab -->
        <template v-else-if="activeTab === 'pending'">
            <!-- Desktop Table -->
            <div class="table-wrapper d-none d-md-block animate-fade-in-up">
                <div class="table-scroll">
                    <table class="user-table">
                        <thead>
                            <tr>
                                <th>User</th>
                                <th>Email</th>
                                <th>Registered</th>
                                <th class="th-actions">Actions</th>
                            </tr>
                        </thead>
                        <tbody>
                            <tr v-for="(user, i) in pendingUsers" :key="user.id" class="user-row" :style="{ animationDelay: `${i * 0.04}s` }">
                                <td>
                                    <div class="user-identity">
                                        <span class="user-avatar">{{ getInitials(user.full_name) }}</span>
                                        <span class="user-name">{{ user.full_name || "Unnamed" }}</span>
                                    </div>
                                </td>
                                <td class="user-email">{{ user.email }}</td>
                                <td class="user-email">{{ formatDate(user.created_at) }}</td>
                                <td>
                                    <div class="action-group">
                                        <button class="btn-action btn-approve" @click="approveUser(user.id)" title="Approve">
                                            <i class="bi bi-check-lg"></i>
                                        </button>
                                        <button class="btn-action btn-reject" @click="openModal('reject', user)" title="Reject">
                                            <i class="bi bi-x-lg"></i>
                                        </button>
                                    </div>
                                </td>
                            </tr>
                        </tbody>
                    </table>
                </div>
                <div v-if="pendingLoading" class="empty-state">
                    <i class="bi bi-hourglass-split"></i>
                    <p>Loading...</p>
                </div>
                <div v-else-if="pendingUsers.length === 0" class="empty-state">
                    <i class="bi bi-hourglass-split"></i>
                    <p>No pending approvals</p>
                </div>
            </div>

            <!-- Mobile Cards -->
            <div class="d-md-none">
                <div v-for="(user, i) in pendingUsers" :key="user.id" class="user-card animate-fade-in-up" :style="{ animationDelay: `${i * 0.06}s` }">
                    <div class="user-card-header">
                        <div class="user-identity">
                            <span class="user-avatar">{{ getInitials(user.full_name) }}</span>
                            <div>
                                <div class="user-name">{{ user.full_name || "Unnamed" }}</div>
                                <div class="user-email">{{ user.email }}</div>
                            </div>
                        </div>
                    </div>
                    <div class="user-card-body">
                        <div class="chip-row">
                            <span class="status-chip status-pending">
                                <i class="bi bi-hourglass-split"></i> Pending
                            </span>
                            <span class="user-email">{{ formatDate(user.created_at) }}</span>
                        </div>
                        <div class="action-group">
                            <button class="btn-action btn-approve" @click="approveUser(user.id)">
                                <i class="bi bi-check-lg"></i> Approve
                            </button>
                            <button class="btn-action btn-reject" @click="openModal('reject', user)">
                                <i class="bi bi-x-lg"></i> Reject
                            </button>
                        </div>
                    </div>
                </div>
                <div v-if="pendingLoading" class="empty-state">
                    <i class="bi bi-hourglass-split"></i>
                    <p>Loading...</p>
                </div>
                <div v-else-if="pendingUsers.length === 0" class="empty-state">
                    <i class="bi bi-hourglass-split"></i>
                    <p>No pending approvals</p>
                </div>
            </div>
        </template>

        <!-- Invite Links Tab -->
        <template v-else-if="activeTab === 'invites'">
            <div class="invites-header animate-fade-in-up">
                <p class="invites-hint">Share invite links with team members to let them join your operation.</p>
                <button class="btn-add" @click="generateInvite" :disabled="generatingInvite">
                    <span v-if="generatingInvite" class="spinner-border spinner-border-sm me-1"></span>
                    <i v-else class="bi bi-plus-lg me-1"></i>
                    Generate Invite Link
                </button>
            </div>

            <!-- Desktop Table -->
            <div class="table-wrapper d-none d-md-block animate-fade-in-up">
                <div class="table-scroll">
                    <table class="user-table">
                        <thead>
                            <tr>
                                <th>Code</th>
                                <th>Created</th>
                                <th>Expires</th>
                                <th>Status</th>
                                <th>Used By</th>
                                <th class="th-actions">Actions</th>
                            </tr>
                        </thead>
                        <tbody>
                            <tr v-for="(invite, i) in invites" :key="invite.id" class="user-row" :style="{ animationDelay: `${i * 0.04}s` }">
                                <td><span class="invite-code">{{ invite.code }}</span></td>
                                <td class="user-email">{{ formatDate(invite.created_at) }}</td>
                                <td class="user-email">{{ formatDate(invite.expires_at) }}</td>
                                <td>
                                    <span class="status-chip" :class="inviteStatusClass(invite.status)">
                                        {{ capitalize(invite.status || 'active') }}
                                    </span>
                                </td>
                                <td class="user-email">{{ invite.used_by_id ? `User #${invite.used_by_id}` : '—' }}</td>
                                <td>
                                    <div class="action-group">
                                        <button class="btn-action" @click="copyInviteLink(invite.code)" title="Copy invite link" :disabled="invite.status !== 'active'">
                                            <i class="bi bi-clipboard"></i>
                                        </button>
                                        <button class="btn-action btn-revoke" @click="revokeInvite(invite.id)" title="Revoke" :disabled="invite.status !== 'active'">
                                            <i class="bi bi-x-circle"></i>
                                        </button>
                                    </div>
                                </td>
                            </tr>
                        </tbody>
                    </table>
                </div>
                <div v-if="invitesLoading" class="empty-state">
                    <i class="bi bi-hourglass-split"></i>
                    <p>Loading...</p>
                </div>
                <div v-else-if="invites.length === 0" class="empty-state">
                    <i class="bi bi-envelope-paper"></i>
                    <p>No invites generated yet</p>
                </div>
            </div>

            <!-- Mobile Cards -->
            <div class="d-md-none">
                <div v-for="(invite, i) in invites" :key="invite.id" class="user-card animate-fade-in-up" :style="{ animationDelay: `${i * 0.06}s` }">
                    <div class="user-card-header">
                        <div class="user-identity">
                            <span class="user-avatar"><i class="bi bi-key"></i></span>
                            <div>
                                <div class="user-name"><span class="invite-code">{{ invite.code }}</span></div>
                                <div class="user-email">Expires {{ formatDate(invite.expires_at) }}</div>
                            </div>
                        </div>
                    </div>
                    <div class="user-card-body">
                        <div class="chip-row">
                            <span class="status-chip" :class="inviteStatusClass(invite.status)">
                                {{ capitalize(invite.status || 'active') }}
                            </span>
                        </div>
                        <div class="action-group">
                            <button class="btn-action" @click="copyInviteLink(invite.code)" :disabled="invite.status !== 'active'">
                                <i class="bi bi-clipboard"></i> Copy Link
                            </button>
                            <button class="btn-action btn-revoke" @click="revokeInvite(invite.id)" :disabled="invite.status !== 'active'">
                                <i class="bi bi-x-circle"></i> Revoke
                            </button>
                        </div>
                    </div>
                </div>
                <div v-if="invitesLoading" class="empty-state">
                    <i class="bi bi-hourglass-split"></i>
                    <p>Loading...</p>
                </div>
                <div v-else-if="invites.length === 0" class="empty-state">
                    <i class="bi bi-envelope-paper"></i>
                    <p>No invites generated yet</p>
                </div>
            </div>
        </template>

        <!-- Confirmation Modal -->
        <div class="modal fade" id="confirmModal" tabindex="-1" aria-hidden="true" ref="modalRef">
            <div class="modal-dialog modal-dialog-centered modal-sm">
                <div class="modal-content confirm-modal">
                    <div class="modal-body">
                        <div class="modal-icon" :class="modalIconClass">
                            <i class="bi" :class="modalIconName"></i>
                        </div>
                        <h5 class="modal-title">{{ modalTitle }}</h5>

                        <!-- Role change: radio options -->
                        <template v-if="modalAction === 'role'">
                            <p class="modal-desc">
                                Select a new role for <strong>{{ modalUser?.full_name || modalUser?.email }}</strong>
                            </p>
                            <div class="role-options">
                                <label
                                    v-for="role in availableRoles"
                                    :key="role"
                                    class="role-option"
                                    :class="{ selected: selectedRole === role, current: isCurrentRole(modalUser, role) }"
                                >
                                    <input type="radio" v-model="selectedRole" :value="role" :disabled="isCurrentRole(modalUser, role)" />
                                    <span class="role-option-dot"></span>
                                    <span class="role-option-label">
                                        <span class="role-option-name">{{ capitalize(role) }}</span>
                                        <span v-if="isCurrentRole(modalUser, role)" class="role-option-current">Current</span>
                                    </span>
                                </label>
                            </div>
                        </template>

                        <!-- Revoke / Reject descriptions -->
                        <template v-else-if="modalAction === 'revoke'">
                            <p class="modal-desc">
                                Revoke access for <strong>{{ modalUser?.full_name || modalUser?.email }}</strong>?
                                They will no longer be able to log in.
                            </p>
                        </template>
                        <template v-else-if="modalAction === 'reject'">
                            <p class="modal-desc">
                                Reject the request from <strong>{{ modalUser?.full_name || modalUser?.email }}</strong>?
                                They will not be granted access.
                            </p>
                        </template>

                        <!-- Verify / Status descriptions -->
                        <template v-else>
                            <p class="modal-desc">
                                <template v-if="modalAction === 'verify'">
                                    Verify <strong>{{ modalUser?.full_name || modalUser?.email }}</strong>? This will grant them full access.
                                </template>
                                <template v-else-if="modalUser?.is_active">
                                    Deactivate <strong>{{ modalUser?.full_name || modalUser?.email }}</strong>? They will lose access until reactivated.
                                </template>
                                <template v-else>
                                    Activate <strong>{{ modalUser?.full_name || modalUser?.email }}</strong>? They will regain access.
                                </template>
                            </p>
                        </template>
                    </div>
                    <div class="modal-footer">
                        <button type="button" class="btn-modal btn-modal-cancel" data-bs-dismiss="modal">Cancel</button>
                        <button
                            type="button"
                            class="btn-modal btn-modal-confirm"
                            :class="modalConfirmClass"
                            :disabled="modalAction === 'role' && (!selectedRole || isCurrentRole(modalUser, selectedRole))"
                            @click="confirmAction"
                        >
                            {{ modalConfirmLabel }}
                        </button>
                    </div>
                </div>
            </div>
        </div>
    </div>
</template>

<script setup>
import { ref, computed, onMounted, onBeforeUnmount } from "vue";
import { Modal } from "bootstrap";
import api from "../utils/api";
import { useNotificationStore } from "@/stores/notification";

const notificationStore = useNotificationStore();

const allUsers = ref([]);
const loading = ref(true);
const modalRef = ref(null);
const modalAction = ref("");
const modalUser = ref(null);
const selectedRole = ref("");
let bsModal = null;

const activeTab = ref('users');
const pendingUsers = ref([]);
const pendingLoading = ref(false);
const pendingLoaded = ref(false);
const invites = ref([]);
const invitesLoading = ref(false);
const invitesLoaded = ref(false);
const generatingInvite = ref(false);

const availableRoles = ["admin", "manager"];

function capitalize(str) {
    if (!str) return "";
    return str.charAt(0).toUpperCase() + str.slice(1).toLowerCase();
}

function getInitials(name) {
    if (!name) return "?";
    return name.split(" ").map((w) => w[0]).join("").toUpperCase().slice(0, 2);
}

function isCurrentRole(user, role) {
    return user?.roles?.some((r) => r.name === role) ?? false;
}

function getUserCurrentRole(user) {
    return user?.roles?.[0]?.name || "";
}

function formatDate(d) {
    if (!d) return '—';
    return new Date(d).toLocaleDateString('en-GB', { day: 'numeric', month: 'short', year: 'numeric' });
}

function inviteStatusClass(s) {
    return { active: 'status-active', used: 'status-verified', revoked: 'status-inactive', expired: 'status-unverified' }[s] || '';
}

function membershipChipClass(s) {
    return { ACTIVE: 'status-active', PENDING: 'status-pending', REJECTED: 'status-inactive', REVOKED: 'status-inactive' }[s] || '';
}

function membershipChipIcon(s) {
    return { ACTIVE: 'bi-check-circle-fill', PENDING: 'bi-hourglass-split', REJECTED: 'bi-x-circle-fill', REVOKED: 'bi-slash-circle-fill' }[s] || 'bi-question-circle';
}

// --- Tab switching ---
function switchTab(tab) {
    activeTab.value = tab;
    if (tab === 'pending' && !pendingLoaded.value) fetchPendingUsers();
    if (tab === 'invites' && !invitesLoaded.value) fetchInvites();
}

// --- Modal computed helpers ---
const modalTitle = computed(() => {
    if (modalAction.value === "role") return "Change Role";
    if (modalAction.value === "verify") return "Verify User";
    if (modalAction.value === "revoke") return "Revoke Access";
    if (modalAction.value === "reject") return "Reject User";
    return modalUser.value?.is_active ? "Deactivate User" : "Activate User";
});

const modalIconClass = computed(() => {
    if (modalAction.value === "role") return "icon-role";
    if (modalAction.value === "verify") return "icon-verify";
    return "icon-status";
});

const modalIconName = computed(() => {
    if (modalAction.value === "role") return "bi-person-gear";
    if (modalAction.value === "verify") return "bi-patch-check";
    if (modalAction.value === "revoke") return "bi-slash-circle";
    if (modalAction.value === "reject") return "bi-x-circle";
    return modalUser.value?.is_active ? "bi-person-slash" : "bi-person-check";
});

const modalConfirmLabel = computed(() => {
    if (modalAction.value === "role") return "Change Role";
    if (modalAction.value === "verify") return "Verify";
    if (modalAction.value === "revoke" || modalAction.value === "reject") return "Confirm";
    return modalUser.value?.is_active ? "Deactivate" : "Activate";
});

const modalConfirmClass = computed(() => {
    if (modalAction.value === "status" && modalUser.value?.is_active) return "btn-modal-danger";
    if (modalAction.value === "revoke" || modalAction.value === "reject") return "btn-modal-danger";
    return "";
});

function openModal(action, user) {
    modalAction.value = action;
    modalUser.value = user;
    if (action === "role") {
        const current = getUserCurrentRole(user);
        const other = availableRoles.find((r) => r !== current);
        selectedRole.value = other || "";
    }
    if (!bsModal) bsModal = new Modal(modalRef.value);
    bsModal.show();
}

function confirmAction() {
    if (modalAction.value === "verify") {
        verifyUser(modalUser.value.id);
    } else if (modalAction.value === "status") {
        changeUserStatus(modalUser.value.id, !modalUser.value.is_active);
    } else if (modalAction.value === "role") {
        changeUserRole(modalUser.value.id, selectedRole.value);
    } else if (modalAction.value === "revoke") {
        doRevokeUser(modalUser.value.id);
    } else if (modalAction.value === "reject") {
        doRejectUser(modalUser.value.id);
    }
    bsModal.hide();
}

// --- All Users API ---
const getUsers = async () => {
    try {
        const response = await api.get("/users/all");
        allUsers.value = response.data;
    } catch (error) {
        console.error(error);
    } finally {
        loading.value = false;
    }
};

const verifyUser = async (userId) => {
    try {
        const response = await api.put(`/users/update/${userId}`, { is_verified: true });
        const index = allUsers.value.findIndex((user) => user.id === userId);
        if (index !== -1) allUsers.value[index] = response.data;
    } catch (error) {
        console.error(error);
    }
};

const changeUserStatus = async (userId, status) => {
    try {
        const response = await api.put(`/users/update/${userId}`, { is_active: status });
        const index = allUsers.value.findIndex((user) => user.id === userId);
        if (index !== -1) allUsers.value[index] = response.data;
    } catch (error) {
        console.error(error);
    }
};

const changeUserRole = async (userId, roleName) => {
    try {
        const response = await api.put(`/users/change-role/${userId}`, { role: roleName });
        const index = allUsers.value.findIndex((user) => user.id === userId);
        if (index !== -1) allUsers.value[index] = response.data;
    } catch (error) {
        console.error(error);
    }
};

// --- Pending Approvals API ---
async function fetchPendingUsers() {
    pendingLoading.value = true;
    try {
        const res = await api.get('/users/pending');
        pendingUsers.value = res.data || [];
        pendingLoaded.value = true;
    } catch {}
    finally { pendingLoading.value = false; }
}

async function approveUser(userId) {
    try {
        await api.post(`/users/${userId}/approve`);
        pendingUsers.value = pendingUsers.value.filter(u => u.id !== userId);
        // Refresh all users list if loaded
        if (allUsers.value.length > 0) getUsers();
    } catch {}
}

async function doRejectUser(userId) {
    try {
        await api.post(`/users/${userId}/reject`);
        pendingUsers.value = pendingUsers.value.filter(u => u.id !== userId);
    } catch {}
}

async function doRevokeUser(userId) {
    try {
        const res = await api.post(`/users/${userId}/revoke`);
        const idx = allUsers.value.findIndex(u => u.id === userId);
        if (idx !== -1) allUsers.value[idx] = res.data;
    } catch {}
}

// --- Invites API ---
async function fetchInvites() {
    invitesLoading.value = true;
    try {
        const res = await api.get('/invites');
        invites.value = res.data || [];
        invitesLoaded.value = true;
    } catch {}
    finally { invitesLoading.value = false; }
}

async function generateInvite() {
    generatingInvite.value = true;
    try {
        const res = await api.post('/invites');
        invites.value.unshift(res.data);
        invitesLoaded.value = true;
    } catch {}
    finally { generatingInvite.value = false; }
}

async function revokeInvite(inviteId) {
    try {
        await api.delete(`/invites/${inviteId}`);
        const idx = invites.value.findIndex(i => i.id === inviteId);
        if (idx !== -1) invites.value[idx] = { ...invites.value[idx], status: 'revoked' };
    } catch {}
}

async function copyInviteLink(code) {
    const url = `${window.location.origin}/register?mode=join&code=${code}`;
    try {
        if (navigator.clipboard) {
            await navigator.clipboard.writeText(url);
        } else {
            const el = document.createElement('textarea');
            el.value = url;
            el.style.position = 'fixed';
            el.style.opacity = '0';
            document.body.appendChild(el);
            el.select();
            document.execCommand('copy');
            document.body.removeChild(el);
        }
        notificationStore.addNotification('Invite link copied to clipboard', 'success');
    } catch {
        notificationStore.addNotification('Failed to copy link', 'error');
    }
}

onMounted(async () => {
    await getUsers();
});

onBeforeUnmount(() => {
    bsModal?.dispose();
});
</script>

<style scoped>
/* ---- Page Layout ---- */
.user-management {
    max-width: 100vw;
}

.page-header {
    margin-bottom: 20px;
}

.page-title {
    font-family: var(--font-display);
    font-size: 1.6rem;
    color: var(--text-primary);
    margin: 0 0 4px;
}

.page-subtitle {
    font-size: 0.85rem;
    color: var(--text-secondary);
    margin: 0;
    letter-spacing: 0.01em;
}

/* ---- Tab Bar ---- */
.tab-bar {
    display: flex;
    gap: 4px;
    background: var(--parchment-deep);
    border-radius: 12px;
    padding: 4px;
    margin-bottom: 24px;
    width: fit-content;
    max-width: 100%;
    overflow-x: auto;
}

.tab-btn {
    display: flex;
    align-items: center;
    gap: 7px;
    padding: 8px 16px;
    border: none;
    background: transparent;
    border-radius: 9px;
    font-size: 0.85rem;
    font-weight: 500;
    color: var(--text-secondary);
    cursor: pointer;
    transition: all var(--transition-fast);
    white-space: nowrap;
    font-family: var(--font-body);
}

.tab-btn.active {
    background: var(--bg-card);
    color: var(--text-primary);
    box-shadow: var(--shadow-sm);
    font-weight: 600;
}

.tab-btn:hover:not(.active) {
    color: var(--text-primary);
    background: rgba(138, 154, 123, 0.1);
}

.tab-count {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    min-width: 20px;
    height: 20px;
    padding: 0 6px;
    border-radius: 10px;
    font-size: 0.72rem;
    font-weight: 700;
    background: rgba(107, 109, 107, 0.12);
    color: var(--text-secondary);
}

.tab-btn.active .tab-count {
    background: rgba(74, 103, 65, 0.12);
    color: var(--moss);
}

.tab-count-alert {
    background: rgba(181, 105, 77, 0.15) !important;
    color: var(--sienna) !important;
}

/* ---- Invites Header ---- */
.invites-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 20px;
    gap: 12px;
    flex-wrap: wrap;
}

.invites-hint {
    font-size: 0.85rem;
    color: var(--text-secondary);
    margin: 0;
}

.btn-add {
    display: inline-flex;
    align-items: center;
    padding: 8px 16px;
    border-radius: 9px;
    border: 1.5px solid var(--moss);
    background: transparent;
    color: var(--moss);
    font-size: 0.85rem;
    font-weight: 600;
    font-family: var(--font-body);
    cursor: pointer;
    transition: all var(--transition-fast);
    white-space: nowrap;
}

.btn-add:hover:not(:disabled) {
    background: rgba(74, 103, 65, 0.08);
}

.btn-add:disabled {
    opacity: 0.5;
    cursor: not-allowed;
}

/* ---- Invite Code ---- */
.invite-code {
    font-family: monospace;
    font-size: 0.82rem;
    background: var(--parchment-deep);
    padding: 2px 6px;
    border-radius: 4px;
    letter-spacing: 0.03em;
}

/* ---- Table ---- */
.table-wrapper {
    background: var(--bg-card);
    border: 1px solid var(--border-light);
    border-radius: 14px;
    overflow: hidden;
    box-shadow: var(--shadow-sm);
}

.table-scroll {
    overflow-x: auto;
    -webkit-overflow-scrolling: touch;
}

.user-table {
    width: 100%;
    min-width: 720px;
    border-collapse: collapse;
}

.user-table thead th {
    font-size: 0.72rem;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 0.06em;
    color: var(--text-secondary);
    padding: 14px 18px;
    border-bottom: 1px solid var(--border-light);
    background: var(--parchment-deep);
    text-align: left;
    white-space: nowrap;
}

.th-actions {
    text-align: right !important;
    padding-right: 22px !important;
}

.user-table tbody tr {
    transition: background var(--transition-fast);
}

.user-table tbody tr:hover {
    background: rgba(138, 154, 123, 0.06);
}

.user-table tbody td {
    padding: 12px 18px;
    border-bottom: 1px solid var(--border-light);
    vertical-align: middle;
    font-size: 0.88rem;
}

.user-table tbody tr:last-child td {
    border-bottom: none;
}

/* ---- User Identity ---- */
.user-identity {
    display: flex;
    align-items: center;
    gap: 12px;
}

.user-avatar {
    width: 36px;
    height: 36px;
    border-radius: 10px;
    background: var(--moss-faded);
    color: var(--moss);
    font-size: 0.72rem;
    font-weight: 700;
    letter-spacing: 0.02em;
    display: flex;
    align-items: center;
    justify-content: center;
    flex-shrink: 0;
}

.user-name {
    font-weight: 600;
    font-size: 0.9rem;
    color: var(--text-primary);
    white-space: nowrap;
}

.user-email {
    font-size: 0.82rem;
    color: var(--text-secondary);
}

/* ---- Role Chips ---- */
.role-chips {
    display: flex;
    gap: 5px;
    flex-wrap: wrap;
}

.role-chip {
    display: inline-flex;
    align-items: center;
    font-size: 0.72rem;
    font-weight: 600;
    padding: 3px 10px;
    border-radius: 20px;
    letter-spacing: 0.02em;
    text-transform: capitalize;
}

.role-admin {
    background: rgba(181, 105, 77, 0.12);
    color: var(--sienna);
}

.role-manager {
    background: rgba(196, 163, 90, 0.14);
    color: #8a6f2a;
}

.role-user {
    background: rgba(138, 154, 123, 0.14);
    color: var(--sage);
}

.role-none {
    background: rgba(107, 109, 107, 0.1);
    color: var(--text-secondary);
}

/* ---- Status Chips ---- */
.status-chip {
    display: inline-flex;
    align-items: center;
    gap: 5px;
    font-size: 0.75rem;
    font-weight: 600;
    padding: 4px 10px;
    border-radius: 20px;
    letter-spacing: 0.01em;
    white-space: nowrap;
}

.status-chip i {
    font-size: 0.7rem;
}

.status-active {
    background: rgba(74, 103, 65, 0.1);
    color: var(--moss);
}

.status-inactive {
    background: rgba(181, 105, 77, 0.1);
    color: var(--sienna);
}

.status-verified {
    background: rgba(74, 103, 65, 0.1);
    color: var(--moss);
}

.status-unverified {
    background: rgba(196, 163, 90, 0.12);
    color: #9a7d2e;
}

.status-pending {
    background: rgba(196, 163, 90, 0.12);
    color: #8a6f2a;
}

/* ---- Action Buttons ---- */
.action-group {
    display: flex;
    align-items: center;
    gap: 6px;
    justify-content: flex-end;
}

.btn-action {
    width: 34px;
    height: 34px;
    border-radius: 9px;
    border: 1.5px solid var(--border);
    background: transparent;
    color: var(--text-secondary);
    font-size: 1rem;
    cursor: pointer;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    transition: all var(--transition-fast);
}

.btn-action:hover:not(:disabled) {
    border-color: var(--moss);
    color: var(--moss);
    background: rgba(74, 103, 65, 0.06);
}

.btn-role:hover:not(:disabled) {
    border-color: var(--harvest);
    color: #8a6f2a;
    background: rgba(196, 163, 90, 0.08);
}

.btn-status:hover:not(:disabled),
.btn-revoke:hover:not(:disabled),
.btn-reject:hover:not(:disabled) {
    border-color: var(--sienna);
    color: var(--sienna);
    background: rgba(181, 105, 77, 0.06);
}

.btn-approve:hover:not(:disabled) {
    border-color: var(--moss);
    color: var(--moss);
    background: rgba(74, 103, 65, 0.06);
}

.btn-action:disabled {
    opacity: 0.3;
    cursor: not-allowed;
}

/* ---- Mobile Cards ---- */
.user-card {
    background: var(--bg-card);
    border: 1px solid var(--border-light);
    border-radius: 14px;
    margin-bottom: 12px;
    box-shadow: var(--shadow-sm);
    overflow: hidden;
}

.user-card-header {
    padding: 16px 16px 0;
}

.user-card-body {
    padding: 12px 16px 16px;
}

.chip-row {
    display: flex;
    gap: 8px;
    flex-wrap: wrap;
    margin-bottom: 14px;
}

.user-card .action-group {
    justify-content: flex-start;
}

.user-card .btn-action {
    width: auto;
    height: auto;
    padding: 7px 14px;
    font-size: 0.8rem;
    gap: 6px;
    font-weight: 500;
}

/* ---- Empty State ---- */
.empty-state {
    text-align: center;
    padding: 48px 20px;
    color: var(--text-secondary);
}

.empty-state i {
    font-size: 2.4rem;
    opacity: 0.3;
    margin-bottom: 10px;
    display: block;
}

.empty-state p {
    font-size: 0.9rem;
    margin: 0;
}

/* ---- Confirmation Modal ---- */
.confirm-modal {
    border: none;
    border-radius: 16px;
    box-shadow: var(--shadow-lg);
    overflow: hidden;
    background: var(--bg-card);
}

.confirm-modal .modal-body {
    padding: 28px 24px 16px;
    text-align: center;
}

.modal-icon {
    width: 48px;
    height: 48px;
    border-radius: 14px;
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 1.3rem;
    margin: 0 auto 16px;
}

.icon-verify {
    background: rgba(74, 103, 65, 0.1);
    color: var(--moss);
}

.icon-status {
    background: rgba(181, 105, 77, 0.1);
    color: var(--sienna);
}

.icon-role {
    background: rgba(196, 163, 90, 0.12);
    color: #8a6f2a;
}

.modal-title {
    font-family: var(--font-display);
    font-size: 1.15rem;
    margin: 0 0 8px;
    color: var(--text-primary);
}

.modal-desc {
    font-size: 0.85rem;
    color: var(--text-secondary);
    margin: 0;
    line-height: 1.5;
}

/* ---- Role Selection (inside modal) ---- */
.role-options {
    display: flex;
    flex-direction: column;
    gap: 6px;
    margin-top: 16px;
    text-align: left;
}

.role-option {
    display: flex;
    align-items: center;
    gap: 10px;
    padding: 10px 14px;
    border-radius: 10px;
    border: 1.5px solid var(--border-light);
    cursor: pointer;
    transition: all var(--transition-fast);
    background: transparent;
}

.role-option:hover:not(.current) {
    border-color: var(--sage);
    background: rgba(138, 154, 123, 0.04);
}

.role-option.selected:not(.current) {
    border-color: var(--moss);
    background: rgba(74, 103, 65, 0.06);
}

.role-option.current {
    opacity: 0.45;
    cursor: not-allowed;
}

.role-option input[type="radio"] {
    display: none;
}

.role-option-dot {
    width: 16px;
    height: 16px;
    border-radius: 50%;
    border: 2px solid var(--border);
    flex-shrink: 0;
    transition: all var(--transition-fast);
    position: relative;
}

.role-option.selected:not(.current) .role-option-dot {
    border-color: var(--moss);
}

.role-option.selected:not(.current) .role-option-dot::after {
    content: "";
    position: absolute;
    top: 3px;
    left: 3px;
    width: 6px;
    height: 6px;
    border-radius: 50%;
    background: var(--moss);
}

.role-option-label {
    display: flex;
    align-items: center;
    gap: 8px;
    flex: 1;
}

.role-option-name {
    font-size: 0.88rem;
    font-weight: 600;
    color: var(--text-primary);
}

.role-option-current {
    font-size: 0.7rem;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 0.04em;
    color: var(--text-secondary);
    background: rgba(107, 109, 107, 0.1);
    padding: 2px 7px;
    border-radius: 4px;
}

/* ---- Modal Footer ---- */
.confirm-modal .modal-footer {
    border-top: 1px solid var(--border-light);
    padding: 12px 24px;
    display: flex;
    gap: 8px;
    justify-content: flex-end;
}

.btn-modal {
    border: none;
    border-radius: 9px;
    padding: 8px 18px;
    font-size: 0.85rem;
    font-weight: 600;
    font-family: var(--font-body);
    cursor: pointer;
    transition: all var(--transition-fast);
}

.btn-modal:disabled {
    opacity: 0.4;
    cursor: not-allowed;
}

.btn-modal-cancel {
    background: transparent;
    color: var(--text-secondary);
}

.btn-modal-cancel:hover {
    background: var(--parchment-deep);
    color: var(--text-primary);
}

.btn-modal-confirm {
    background: var(--moss);
    color: var(--white);
}

.btn-modal-confirm:hover:not(:disabled) {
    background: var(--moss-light);
}

.btn-modal-danger {
    background: var(--sienna);
}

.btn-modal-danger:hover:not(:disabled) {
    background: var(--sienna-light, var(--sienna));
    opacity: 0.9;
}

/* ---- Responsive ---- */
@media (max-width: 767.98px) {
    .user-management {
        max-width: 100%;
    }

    .page-title {
        font-size: 1.35rem;
    }

    .page-header {
        margin-bottom: 20px;
    }

    .tab-label {
        display: none;
    }

    .tab-btn {
        padding: 8px 12px;
    }
}
</style>
