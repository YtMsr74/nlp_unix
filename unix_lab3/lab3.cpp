#include <iostream>
#include <string>
#include <map>
#include <fstream>
#include <sstream>
#include <iomanip>
#include <cstring>
#include <cerrno>
#include <stdexcept>
#include <sys/types.h>
#include <sys/stat.h>
#include <unistd.h>
#include <dirent.h>

#include <openssl/sha.h>

using namespace std;

string sha1_file(const string& path) {
    ifstream file(path, ios::binary);
    if (!file) {
        throw runtime_error("Couldn't open file");
    }
    SHA_CTX ctx;
    SHA1_Init(&ctx);

    char buf[8192];
    while (file.read(buf, sizeof(buf)) || file.gcount() > 0) {
        SHA1_Update(&ctx, buf, static_cast<size_t>(file.gcount()));
    }
    unsigned char digest[SHA_DIGEST_LENGTH];
    SHA1_Final(digest, &ctx);

    ostringstream oss;
    for (int i = 0; i < SHA_DIGEST_LENGTH; ++i) {
        oss << hex << setw(2) << setfill('0') << static_cast<int>(digest[i]);
    }
    return oss.str();
}

//Рекурсивный обход
void process_dir(const string& dir, map<string, string>& hash_to_original) {
    DIR* d = opendir(dir.c_str());
    if (!d) {
        cerr << strerror(errno) << "\n";
        return;
    }

    struct dirent* entry;
    while ((entry = readdir(d)) != nullptr) {
        string name = entry->d_name;
        if (name == "." || name == "..") continue;

        string full = dir + "/" + name;
        struct stat st;
        //Пропуск симлинков
        if (lstat(full.c_str(), &st) == -1) {
            cerr << strerror(errno) << "\n";
            continue;
        }

        if (S_ISDIR(st.st_mode)) {
            process_dir(full, hash_to_original);
        } else if (S_ISREG(st.st_mode)) {
            //Есть жёсткие ссылки
            if (st.st_nlink > 1) continue;

            try {
                string h = sha1_file(full);
                auto found = hash_to_original.find(h);
                if (found == hash_to_original.end()) {
                    hash_to_original[h] = full;
                } else {
                    const string& original = found->second;
                    cout << "duplicate: " << full << "\n"
                         << "hash: " << h << "\n"
                         << "original: " << original << "\n";

                    //Удаление копии
                    if (unlink(full.c_str()) != 0) {
                        cerr << strerror(errno) << "\n";
                        continue;
                    }
                    //Создание жёсткой ссылки
                    if (link(original.c_str(), full.c_str()) != 0) {
                        cerr << strerror(errno) << "\n";
                    } else {
                        cout << "hard link created\n";
                    }
                }
            } catch (const exception& e) {
                cerr << e.what() << "\n\n";
            }
        }
    }
    closedir(d);
}

int main(int argc, char* argv[]) {
    map<string, string> hash_to_original;
    struct stat st;
    
    if (stat(argv[1], &st) == -1 || !S_ISDIR(st.st_mode)) {
        cerr << "Not directory" << "\n";
        return 1;
    }
    process_dir(argv[1], hash_to_original);

    cout << "unique hashes: " << hash_to_original.size() << "\n";
    return 0;
}