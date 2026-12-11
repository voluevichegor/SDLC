#include "keynest/atomic_writer.hpp"
#include "keynest/backoff_policy.hpp"
#include "keynest/crypto_provider.hpp"
#include "keynest/logger.hpp"
#include "keynest/profile_store.hpp"
#include "keynest/secure_buffer.hpp"
#include "keynest/strength_evaluator.hpp"
#include "keynest/unlock_service.hpp"
#include "keynest/vault_header.hpp"
#include "keynest/vault_model.hpp"
#include "keynest/vault_repository.hpp"

#include <filesystem>
#include <fstream>
#include <iostream>
#include <iterator>
#include <string>
#include <vector>

namespace fs = std::filesystem;

namespace {
int g_passed = 0;
int g_failed = 0;

void expect(bool cond, const char* suite, const char* name) {
    if (cond) {
        ++g_passed;
    } else {
        ++g_failed;
        std::cerr << "[FAIL] " << suite << "::" << name << "\n";
    }
}

fs::path make_temp_dir(const std::string& tag) {
    auto p = fs::temp_directory_path() / ("keynest_test_" + tag);
    std::error_code ec;
    fs::remove_all(p, ec);
    fs::create_directories(p, ec);
    return p;
}

// 1. VaultHeaderTest (6 тестов)
void run_vault_header_tests() {
    keynest::VaultHeader h{};
    h.argon2_mem_kib = 131072;
    h.argon2_ops = 4;
    h.set_keyfile_required(true);
    h.salt[0] = 0xAB;
    h.nonce[23] = 0xCD;

    auto bytes = h.serialize();
    expect(bytes.size() == keynest::kHeaderSizeBytes, "VaultHeaderTest", "SerializedSizeIs56");

    keynest::VaultHeader parsed{};
    expect(keynest::VaultHeader::parse(bytes, parsed) == keynest::HeaderStatus::Ok, "VaultHeaderTest", "RoundTripOk");
    expect(parsed.requires_keyfile() && parsed.argon2_mem_kib == 131072 && parsed.argon2_ops == 4 &&
               parsed.salt[0] == 0xAB && parsed.nonce[23] == 0xCD,
           "VaultHeaderTest", "FieldsPreserved");

    auto bad_magic = bytes;
    bad_magic[0] = 'X';
    expect(keynest::VaultHeader::parse(bad_magic, parsed) == keynest::HeaderStatus::InvalidMagic,
           "VaultHeaderTest", "RejectInvalidMagic");

    auto newer_ver = bytes;
    newer_ver[4] = 2;
    newer_ver[5] = 0;
    expect(keynest::VaultHeader::parse(newer_ver, parsed) == keynest::HeaderStatus::UnsupportedVersion,
           "VaultHeaderTest", "RejectNewerVersion");

    auto weak_kdf = bytes;
    weak_kdf[8] = 1;
    weak_kdf[9] = 0;
    weak_kdf[10] = 0;
    weak_kdf[11] = 0;
    expect(keynest::VaultHeader::parse(weak_kdf, parsed) == keynest::HeaderStatus::WeakKdfParams,
           "VaultHeaderTest", "RejectWeakArgon2Params");
}

// 2. SecureBufferTest (4 теста)
void run_secure_buffer_tests() {
    keynest::SecureBuffer buf("TopSecretMaster!2026");
    expect(buf.size() == 20 && !buf.empty(), "SecureBufferTest", "HoldsSecretBytes");

    std::uint8_t raw[8] = {1, 2, 3, 4, 5, 6, 7, 8};
    keynest::secure_zero(raw, sizeof(raw));
    bool all_zero = true;
    for (auto b : raw) if (b != 0) all_zero = false;
    expect(all_zero, "SecureBufferTest", "SecureZeroWipesMemory");

    keynest::SecureBuffer moved = std::move(buf);
    expect(buf.empty() && moved.size() == 20, "SecureBufferTest", "MoveClearsSource");

    moved.clear();
    expect(moved.empty(), "SecureBufferTest", "ClearEmptiesBuffer");
}

// 3. AtomicWriterTest (5 тестов)
void run_atomic_writer_tests() {
    auto dir = make_temp_dir("atomic");
    auto vault_file = dir / "personal.knv";
    std::vector<std::uint8_t> v1 = {'K', 'N', 'V', '1', 1, 2, 3};
    std::vector<std::uint8_t> v2 = {'K', 'N', 'V', '1', 9, 8, 7, 6};

    expect(keynest::AtomicFileWriter::write_atomic(vault_file, v1), "AtomicWriterTest", "WriteInitialFile");
    expect(fs::exists(vault_file) && !fs::exists(fs::path(vault_file.string() + ".tmp")),
           "AtomicWriterTest", "NoLeftoverTmpFile");
    expect(keynest::AtomicFileWriter::write_atomic(vault_file, v2), "AtomicWriterTest", "OverwriteAtomically");

    auto backup_dir = dir / "backup";
    auto b1 = keynest::BackupManager::create_backup(vault_file, backup_dir, "20261123-100001", 2);
    auto b2 = keynest::BackupManager::create_backup(vault_file, backup_dir, "20261123-100002", 2);
    auto b3 = keynest::BackupManager::create_backup(vault_file, backup_dir, "20261123-100003", 2);
    expect(!b1.empty() && !b2.empty() && !b3.empty(), "AtomicWriterTest", "CreateBackupsOk");

    auto kept = keynest::BackupManager::list_backups(backup_dir, "personal");
    expect(kept.size() == 2 && !fs::exists(b1), "AtomicWriterTest", "RotateBackupsToLimit");

    std::error_code ec;
    fs::remove_all(dir, ec);
}

// 4. BackoffPolicyTest (5 тестов)
void run_backoff_policy_tests() {
    keynest::BackoffPolicy p;
    expect(p.record_failure() == 0 && p.record_failure() == 0, "BackoffPolicyTest", "FirstTwoAttemptsNoDelay");
    expect(p.record_failure() == 2, "BackoffPolicyTest", "ThirdAttemptDelay2s");
    expect(p.record_failure() == 4 && p.record_failure() == 8 && p.record_failure() == 16,
           "BackoffPolicyTest", "ExponentialDoubling");
    expect(p.record_failure() == 30 && p.record_failure() == 30, "BackoffPolicyTest", "CapAt30Seconds");
    p.record_success();
    expect(p.failed_attempts() == 0 && p.record_failure() == 0, "BackoffPolicyTest", "ResetOnSuccess");
}

// 5. VaultModelTest (5 тестов)
void run_vault_model_tests() {
    keynest::VaultModel vm;
    keynest::Entry invalid{};
    expect(!vm.add_entry(invalid), "VaultModelTest", "RejectEntryWithoutTitle");

    keynest::Entry gh{};
    gh.id = "1";
    gh.title = "GitHub Учёба";
    gh.username = "voluevichegor";
    gh.password = "SuperSecretPass99!";
    gh.url = "https://github.com/login";
    gh.tags = {"git", "учёба"};
    for (int i = 1; i <= 12; ++i) {
        gh.update_password("Pass_" + std::to_string(i), i);
    }
    expect(gh.history.size() == keynest::Entry::kMaxHistory, "VaultModelTest", "HistoryCappedAt10");

    vm.add_entry(gh);
    expect(vm.search("учеба").size() == 1, "VaultModelTest", "SearchNormalizesYoAndCase");
    expect(vm.search("Pass_12").empty(), "VaultModelTest", "SearchNeverMatchesPasswords");

    keynest::Entry old_trash{};
    old_trash.id = "2";
    old_trash.title = "Old Service";
    old_trash.trashed_day = 100;
    vm.add_entry(old_trash);
    expect(vm.purge_expired_trash(135, 30) == 1 && vm.entries().size() == 1,
           "VaultModelTest", "PurgeTrashOlderThan30Days");
}

// 6. StrengthAndLoggerTest (5 тестов)
void run_strength_and_logger_tests() {
    expect(keynest::StrengthEvaluator::evaluate("password").level == keynest::StrengthLevel::Weak,
           "StrengthAndLoggerTest", "CommonPasswordIsWeak");
    expect(keynest::StrengthEvaluator::evaluate("qwerty123456").level == keynest::StrengthLevel::Weak,
           "StrengthAndLoggerTest", "KeyboardSequencePenalized");
    auto strong = keynest::StrengthEvaluator::evaluate("q7#Vt9mL!x2RkP4w@zJe");
    expect(strong.level == keynest::StrengthLevel::VeryHigh && strong.bits >= 80.0,
           "StrengthAndLoggerTest", "GeneratedPasswordIsVeryHigh");

    auto dir = make_temp_dir("logs");
    auto log_path = dir / "keynest.log";
    keynest::RotatingLogger logger(log_path, 64, 3);
    logger.register_secret("MyMasterSecret42!");
    logger.log("INFO", "Unlock failed for MyMasterSecret42! on personal.knv");
    logger.log("INFO", "Second long event line to trigger rotation safely");
    logger.log("INFO", "Third long event line after rotation check");

    std::ifstream ifs(log_path);
    std::string content((std::istreambuf_iterator<char>(ifs)), std::istreambuf_iterator<char>());
    expect(content.find("MyMasterSecret42!") == std::string::npos,
           "StrengthAndLoggerTest", "SecretNeverWrittenToLog");
    expect(fs::exists(fs::path(log_path.string() + ".1")),
           "StrengthAndLoggerTest", "LogRotatesWhenExceedingLimit");

    std::error_code ec;
    fs::remove_all(dir, ec);
}

// 7. UnlockServiceTest (6 тестов — итерация 2, UC02)
void run_unlock_service_tests() {
    auto dir = make_temp_dir("unlock_svc");
    auto vault_path = dir / "personal.knv";
    auto backup_dir = dir / "backup";
    auto profile_dir = dir / "profile";
    auto log_path = profile_dir / "keynest.log";

    keynest::KeyNestCryptoProvider crypto;
    keynest::FileVaultRepository repo(10);
    keynest::FileProfileStore profile(profile_dir);
    keynest::RotatingLogger logger(log_path);
    keynest::UnlockService svc(crypto, repo, profile, logger);

    const std::string payload_str = R"({"entries":[{"id":"1","title":"GitHub"}]})";
    const std::vector<std::uint8_t> payload(payload_str.begin(), payload_str.end());
    keynest::SecureBuffer master("CorrectHorseBattery!2026");
    const bool created = svc.create_vault(vault_path, master, {}, false, payload);

    keynest::UnlockRequest missing_req{};
    missing_req.vault_path = dir / "absent.knv";
    missing_req.backup_dir = backup_dir;
    missing_req.vault_id = "absent";
    missing_req.master_password = keynest::SecureBuffer("any");
    missing_req.now_sec = 1000;
    expect(svc.unlock(missing_req).status == keynest::UnlockStatus::FileNotFound,
           "UnlockServiceTest", "MissingVaultReturnsFileNotFound");

    keynest::UnlockRequest ok_req{};
    ok_req.vault_path = vault_path;
    ok_req.backup_dir = backup_dir;
    ok_req.vault_id = "personal";
    ok_req.master_password = keynest::SecureBuffer("CorrectHorseBattery!2026");
    ok_req.now_sec = 1000;
    auto ok_res = svc.unlock(ok_req);
    expect(created && ok_res.status == keynest::UnlockStatus::Ok && ok_res.plaintext == payload,
           "UnlockServiceTest", "CreateAndUnlockWithValidPasswordSucceeds");

    keynest::UnlockRequest bad_req{};
    bad_req.vault_path = vault_path;
    bad_req.backup_dir = backup_dir;
    bad_req.vault_id = "personal";
    bad_req.now_sec = 2000;
    bad_req.master_password = keynest::SecureBuffer("Wrong1");
    auto r1 = svc.unlock(bad_req);
    bad_req.master_password = keynest::SecureBuffer("Wrong2");
    auto r2 = svc.unlock(bad_req);
    expect(r1.status == keynest::UnlockStatus::WrongPassword && r1.lockout_remaining_sec == 0 &&
               r2.status == keynest::UnlockStatus::WrongPassword && r2.failed_attempts == 2,
           "UnlockServiceTest", "FirstTwoFailuresHaveNoLockout");

    bad_req.master_password = keynest::SecureBuffer("Wrong3");
    auto r3 = svc.unlock(bad_req);
    expect(r3.status == keynest::UnlockStatus::WrongPassword && r3.failed_attempts == 3 &&
               r3.lockout_remaining_sec == 2,
           "UnlockServiceTest", "ThirdFailureTriggers2sBackoff");

    keynest::UnlockRequest during_lock{};
    during_lock.vault_path = vault_path;
    during_lock.backup_dir = backup_dir;
    during_lock.vault_id = "personal";
    during_lock.master_password = keynest::SecureBuffer("CorrectHorseBattery!2026");
    during_lock.now_sec = 2001;
    auto r_lock = svc.unlock(during_lock);
    expect(r_lock.status == keynest::UnlockStatus::LockedOut && r_lock.lockout_remaining_sec == 1,
           "UnlockServiceTest", "ActiveLockoutBlocksEvenValidPassword");

    during_lock.now_sec = 2005;
    auto r_after = svc.unlock(during_lock);
    expect(r_after.status == keynest::UnlockStatus::Ok && r_after.failed_attempts == 0 &&
               profile.load_state("personal").failed_attempts == 0,
           "UnlockServiceTest", "SuccessAfterLockoutResetsAttempts");

    std::error_code ec;
    fs::remove_all(dir, ec);
}

// 8. KeyfileUnlockTest (4 теста — итерация 2, F-12 / ADR-0007)
void run_keyfile_unlock_tests() {
    auto dir = make_temp_dir("keyfile");
    auto vault_path = dir / "twofactor.knv";
    auto profile_dir = dir / "profile";
    keynest::KeyNestCryptoProvider crypto;
    keynest::FileVaultRepository repo(10);
    keynest::FileProfileStore profile(profile_dir);
    keynest::RotatingLogger logger(profile_dir / "keynest.log");
    keynest::UnlockService svc(crypto, repo, profile, logger);

    const std::vector<std::uint8_t> kf_good = {0x10, 0x22, 0x33, 0x44, 0x55, 0x66, 0x77, 0x88};
    const std::vector<std::uint8_t> kf_bad = {0x10, 0x22, 0x33, 0x44, 0x55, 0x66, 0x77, 0x99};
    const std::vector<std::uint8_t> plain = {'K', 'e', 'y', 'N', 'e', 's', 't', '-', '2', 'F', 'A'};

    svc.create_vault(vault_path, keynest::SecureBuffer("Master2FA!"), kf_good, true, plain);

    keynest::UnlockRequest no_kf{};
    no_kf.vault_path = vault_path;
    no_kf.backup_dir = dir / "backup";
    no_kf.vault_id = "twofactor";
    no_kf.master_password = keynest::SecureBuffer("Master2FA!");
    no_kf.has_keyfile = false;
    no_kf.now_sec = 500;
    expect(svc.unlock(no_kf).status == keynest::UnlockStatus::KeyfileRequired,
           "KeyfileUnlockTest", "RejectsMissingKeyfileWhenFlagSet");

    keynest::UnlockRequest wrong_kf{};
    wrong_kf.vault_path = vault_path;
    wrong_kf.backup_dir = dir / "backup";
    wrong_kf.vault_id = "twofactor";
    wrong_kf.master_password = keynest::SecureBuffer("Master2FA!");
    wrong_kf.keyfile_bytes = kf_bad;
    wrong_kf.has_keyfile = true;
    wrong_kf.now_sec = 501;
    expect(svc.unlock(wrong_kf).status == keynest::UnlockStatus::WrongPassword,
           "KeyfileUnlockTest", "RejectsWrongKeyfileBytes");

    keynest::UnlockRequest valid_kf{};
    valid_kf.vault_path = vault_path;
    valid_kf.backup_dir = dir / "backup";
    valid_kf.vault_id = "twofactor";
    valid_kf.master_password = keynest::SecureBuffer("Master2FA!");
    valid_kf.keyfile_bytes = kf_good;
    valid_kf.has_keyfile = true;
    valid_kf.now_sec = 502;
    auto ok = svc.unlock(valid_kf);
    expect(ok.status == keynest::UnlockStatus::Ok && ok.plaintext == plain,
           "KeyfileUnlockTest", "UnlocksWithMatchingPasswordAndKeyfile");

    // Изменение байта заголовка KNV1 (argon2_ops) должно нарушить аутентификацию AAD
    std::ifstream ifs(vault_path, std::ios::binary);
    std::vector<std::uint8_t> tampered((std::istreambuf_iterator<char>(ifs)), std::istreambuf_iterator<char>());
    ifs.close();
    tampered[12] = static_cast<std::uint8_t>(tampered[12] + 1U);  // argon2_ops (остаётся >= 3)
    keynest::AtomicFileWriter::write_atomic(vault_path, tampered);
    auto tam_res = svc.unlock(valid_kf);
    expect(tam_res.status == keynest::UnlockStatus::WrongPassword,
           "KeyfileUnlockTest", "HeaderTamperingFailsAadVerification");

    std::error_code ec;
    fs::remove_all(dir, ec);
}

// 9. CorruptedVaultRecoveryTest (4 теста — итерация 2, REQ-REL-002)
void run_corrupted_vault_recovery_tests() {
    auto dir = make_temp_dir("corrupted");
    auto vault_path = dir / "work.knv";
    auto backup_dir = dir / "backup";
    auto profile_dir = dir / "profile";

    keynest::KeyNestCryptoProvider crypto;
    keynest::FileVaultRepository repo(10);
    keynest::FileProfileStore profile(profile_dir);
    keynest::RotatingLogger logger(profile_dir / "keynest.log");
    keynest::UnlockService svc(crypto, repo, profile, logger);

    const std::vector<std::uint8_t> plain = {'O', 'K'};
    svc.create_vault(vault_path, keynest::SecureBuffer("WorkPass#1"), {}, false, plain);
    keynest::BackupManager::create_backup(vault_path, backup_dir, "20261201-090000", 10);
    keynest::BackupManager::create_backup(vault_path, backup_dir, "20261202-090000", 10);

    // Портим сигнатуру файла
    const std::vector<std::uint8_t> garbage = {'B', 'A', 'D', '!', 0, 1, 2, 3, 4, 5};
    keynest::AtomicFileWriter::write_atomic(vault_path, garbage);

    keynest::UnlockRequest req{};
    req.vault_path = vault_path;
    req.backup_dir = backup_dir;
    req.vault_id = "work";
    req.master_password = keynest::SecureBuffer("WorkPass#1");
    req.now_sec = 3000;
    auto res = svc.unlock(req);
    expect(res.status == keynest::UnlockStatus::Corrupted && res.available_backups.size() == 2,
           "CorruptedVaultRecoveryTest", "InvalidMagicReturnsCorruptedAndListsBackups");

    // Проверяем, что повреждённый файл не был перезаписан и счётчик ошибок не увеличился
    std::ifstream ifs(vault_path, std::ios::binary);
    std::vector<std::uint8_t> after_bytes((std::istreambuf_iterator<char>(ifs)), std::istreambuf_iterator<char>());
    expect(after_bytes == garbage, "CorruptedVaultRecoveryTest", "DamagedFilePreservedUnchanged");
    expect(profile.load_state("work").failed_attempts == 0,
           "CorruptedVaultRecoveryTest", "CorruptedOpenDoesNotIncrementBackoff");

    // Усечённый шифротекст (< 16 байт тега) при валидном заголовке KNV1
    keynest::VaultHeader valid_hdr{};
    auto truncated = valid_hdr.serialize();
    truncated.push_back(0xAA);
    keynest::AtomicFileWriter::write_atomic(vault_path, truncated);
    auto trunc_res = svc.unlock(req);
    expect(trunc_res.status == keynest::UnlockStatus::Corrupted,
           "CorruptedVaultRecoveryTest", "TruncatedCiphertextDetectedAsCorrupted");

    std::error_code ec;
    fs::remove_all(dir, ec);
}

// 10. ProfileBackoffPersistenceTest (4 теста — итерация 2, AppProfileState / REQ-SEC-006 / REQ-SEC-008)
void run_profile_backoff_persistence_tests() {
    auto dir = make_temp_dir("profile_persist");
    auto vault_path = dir / "home.knv";
    auto profile_dir = dir / "profile";
    auto log_path = profile_dir / "keynest.log";

    keynest::KeyNestCryptoProvider crypto;
    keynest::FileVaultRepository repo(10);
    {
        keynest::FileProfileStore profile1(profile_dir);
        keynest::RotatingLogger logger1(log_path);
        keynest::UnlockService svc1(crypto, repo, profile1, logger1);
        const std::vector<std::uint8_t> plain = {'H', 'o', 'm', 'e'};
        svc1.create_vault(vault_path, keynest::SecureBuffer("SuperSecretHome#99"), {}, false, plain);

        for (int i = 0; i < 3; ++i) {
            keynest::UnlockRequest bad{};
            bad.vault_path = vault_path;
            bad.backup_dir = dir / "backup";
            bad.vault_id = "home/vault:01";
            bad.master_password = keynest::SecureBuffer("SuperSecretHome#99_wrong");
            bad.now_sec = 5000;
            svc1.unlock(bad);
        }
    }

    // Имитация перезапуска приложения: новый экземпляр FileProfileStore и UnlockService
    keynest::FileProfileStore profile2(profile_dir);
    keynest::RotatingLogger logger2(log_path);
    keynest::UnlockService svc2(crypto, repo, profile2, logger2);

    const auto loaded = profile2.load_state("home/vault:01");
    expect(loaded.failed_attempts == 3 && loaded.locked_until_sec == 5002,
           "ProfileBackoffPersistenceTest", "BackoffStateSurvivesRestart");
    expect(svc2.remaining_lockout_sec("home/vault:01", 5000) == 2 &&
               svc2.remaining_lockout_sec("home/vault:01", 5005) == 0,
           "ProfileBackoffPersistenceTest", "RemainingLockoutComputedAccurately");
    expect(fs::exists(profile_dir / "profile_home_vault_01.ini"),
           "ProfileBackoffPersistenceTest", "VaultIdSanitizedForProfileFilename");

    keynest::UnlockRequest ok{};
    ok.vault_path = vault_path;
    ok.backup_dir = dir / "backup";
    ok.vault_id = "home/vault:01";
    ok.master_password = keynest::SecureBuffer("SuperSecretHome#99");
    ok.now_sec = 5010;
    svc2.unlock(ok);

    std::ifstream ifs(log_path);
    const std::string log_text((std::istreambuf_iterator<char>(ifs)), std::istreambuf_iterator<char>());
    expect(log_text.find("UNLOCK_FAILURE") != std::string::npos &&
               log_text.find("UNLOCK_SUCCESS") != std::string::npos &&
               log_text.find("SuperSecretHome#99") == std::string::npos,
           "ProfileBackoffPersistenceTest", "AuditLogsEventsWithoutLeakingPassword");

    std::error_code ec;
    fs::remove_all(dir, ec);
}
}  // namespace

int main() {
    run_vault_header_tests();
    run_secure_buffer_tests();
    run_atomic_writer_tests();
    run_backoff_policy_tests();
    run_vault_model_tests();
    run_strength_and_logger_tests();
    run_unlock_service_tests();
    run_keyfile_unlock_tests();
    run_corrupted_vault_recovery_tests();
    run_profile_backoff_persistence_tests();

    std::cout << "KeyNest Core Unit Tests: passed=" << g_passed
              << ", failed=" << g_failed << "\n";
    return g_failed == 0 ? 0 : 1;
}
