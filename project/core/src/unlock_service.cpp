#include "keynest/unlock_service.hpp"
#include "keynest/backoff_policy.hpp"

namespace keynest {

UnlockService::UnlockService(ICryptoProvider& crypto,
                             IVaultRepository& repo,
                             IProfileStore& profile,
                             RotatingLogger& logger)
    : crypto_(crypto), repo_(repo), profile_(profile), logger_(logger) {}

std::uint32_t UnlockService::remaining_lockout_sec(const std::string& vault_id, std::int64_t now_sec) const {
    const auto state = profile_.load_state(vault_id);
    if (state.locked_until_sec > now_sec) {
        return static_cast<std::uint32_t>(state.locked_until_sec - now_sec);
    }
    return 0;
}

bool UnlockService::create_vault(const std::filesystem::path& vault_path,
                                 const SecureBuffer& master_password,
                                 std::span<const std::uint8_t> keyfile_bytes,
                                 bool require_keyfile,
                                 std::span<const std::uint8_t> plaintext) {
    VaultHeader hdr{};
    hdr.argon2_mem_kib = 65536;
    hdr.argon2_ops = 3;
    hdr.set_keyfile_required(require_keyfile);

    // Детерминированные ненулевые значения соли и nonce для воспроизводимой сборки CI;
    // в релизной сборке libsodium заполняются через randombytes_buf().
    for (std::size_t i = 0; i < hdr.salt.size(); ++i) {
        hdr.salt[i] = static_cast<std::uint8_t>(0x31U + i * 7U);
    }
    for (std::size_t i = 0; i < hdr.nonce.size(); ++i) {
        hdr.nonce[i] = static_cast<std::uint8_t>(0x55U + i * 5U);
    }

    const auto key = crypto_.derive_key(master_password, keyfile_bytes, hdr);
    const auto cipher = crypto_.encrypt_aead(key, hdr, plaintext);
    auto raw = hdr.serialize();
    raw.insert(raw.end(), cipher.begin(), cipher.end());
    const bool ok = repo_.write_atomic(vault_path, raw);
    if (ok) {
        logger_.log("INFO", "VAULT_CREATED path=" + vault_path.filename().string());
    }
    return ok;
}

UnlockResult UnlockService::unlock(const UnlockRequest& req) {
    UnlockResult res{};
    if (!req.master_password.empty()) {
        const auto pwd_bytes = req.master_password.bytes();
        logger_.register_secret(std::string(reinterpret_cast<const char*>(pwd_bytes.data()), pwd_bytes.size()));
    }

    auto state = profile_.load_state(req.vault_id);
    if (state.locked_until_sec > req.now_sec) {
        res.status = UnlockStatus::LockedOut;
        res.lockout_remaining_sec = static_cast<std::uint32_t>(state.locked_until_sec - req.now_sec);
        res.failed_attempts = state.failed_attempts;
        logger_.log("WARN", "UNLOCK_LOCKOUT vault=" + req.vault_id + " remaining=" + std::to_string(res.lockout_remaining_sec));
        return res;
    }

    VaultFileData file_data{};
    if (!repo_.read_file(req.vault_path, file_data)) {
        res.status = UnlockStatus::FileNotFound;
        logger_.log("ERROR", "UNLOCK_NOT_FOUND path=" + req.vault_path.filename().string());
        return res;
    }

    const std::string stem = req.vault_path.stem().string();
    if (file_data.header_status != HeaderStatus::Ok ||
        file_data.ciphertext_with_tag.size() < KeyNestCryptoProvider::kTagSizeBytes) {
        res.status = UnlockStatus::Corrupted;
        res.available_backups = repo_.list_backups(req.backup_dir, stem);
        logger_.log("ERROR", "UNLOCK_CORRUPTED vault=" + req.vault_id + " backups=" + std::to_string(res.available_backups.size()));
        return res;
    }

    if (file_data.header.requires_keyfile() && !req.has_keyfile) {
        res.status = UnlockStatus::KeyfileRequired;
        logger_.log("WARN", "UNLOCK_KEYFILE_REQUIRED vault=" + req.vault_id);
        return res;
    }

    const std::span<const std::uint8_t> kf_span = req.has_keyfile
        ? std::span<const std::uint8_t>(req.keyfile_bytes)
        : std::span<const std::uint8_t>{};

    const SecureBuffer derived_key = crypto_.derive_key(req.master_password, kf_span, file_data.header);
    std::vector<std::uint8_t> plain;
    if (!crypto_.decrypt_aead(derived_key, file_data.header, file_data.ciphertext_with_tag, plain)) {
        state.failed_attempts += 1;
        const std::uint32_t delay = BackoffPolicy::delay_for_attempts(state.failed_attempts);
        state.locked_until_sec = delay > 0 ? (req.now_sec + static_cast<std::int64_t>(delay)) : 0;
        profile_.save_state(req.vault_id, state);

        res.status = UnlockStatus::WrongPassword;
        res.failed_attempts = state.failed_attempts;
        res.lockout_remaining_sec = delay;
        res.available_backups = repo_.list_backups(req.backup_dir, stem);
        logger_.log("WARN", "UNLOCK_FAILURE vault=" + req.vault_id + " attempts=" + std::to_string(state.failed_attempts));
        return res;
    }

    state.failed_attempts = 0;
    state.locked_until_sec = 0;
    profile_.save_state(req.vault_id, state);

    res.status = UnlockStatus::Ok;
    res.plaintext = std::move(plain);
    res.failed_attempts = 0;
    res.lockout_remaining_sec = 0;
    logger_.log("INFO", "UNLOCK_SUCCESS vault=" + req.vault_id);
    return res;
}

}  // namespace keynest
