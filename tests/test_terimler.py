"""Glossary consistency: ST-39 (.yontu.json "terimler") and ST-40 (apostrophe vs joined suffix)."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

from ortak import SCRIPTS, engine

GLOSSARY = {"terimler": [{"terim": "dağıtım", "esdeger": ["deployment", "deploy", "konuşlandırma"]}]}


def found(text, rid, config=None):
    return [f for f in engine.lint(text, register="notr", config=config)["findings"] if f["id"] == rid]


class TestSozluk(unittest.TestCase):
    def test_no_glossary_no_finding(self):
        self.assertEqual(found("Dağıtım her gece çalışır. Deployment bitince test başlar.", "ST-39"), [])

    def test_one_finding_per_extra_variant_at_first_use(self):
        text = "Dağıtım gece çalışır. Deployment bitince test başlar. Deployment uzun sürer."
        fs = found(text, "ST-39", GLOSSARY)
        self.assertEqual([f["match"] for f in fs], ["Deployment"])
        self.assertEqual(fs[0]["start"], text.index("Deployment"))
        self.assertIn("\"dağıtım\"", fs[0]["message"])

    def test_two_equivalents_without_the_term(self):
        fs = found("Deploy gece çalışır. Konuşlandırma bitince test başlar.", "ST-39", GLOSSARY)
        self.assertEqual([f["match"] for f in fs], ["Deploy", "Konuşlandırma"])

    def test_longest_variant_wins_and_suffix_counts(self):
        # deployment'ı is one variant (deployment), not deploy plus "ment'ı"
        fs = found("Dağıtımı başlattık. Sonra deployment'ı izledik.", "ST-39", GLOSSARY)
        self.assertEqual([f["match"] for f in fs], ["deployment'ı"])

    def test_one_variant_alone_is_silent(self):
        self.assertEqual(found("Deployment gece çalışır. Deployment'ı izleriz.", "ST-39", GLOSSARY), [])

    def test_gloss_in_parentheses_is_silent(self):
        self.assertEqual(found("Dağıtım (deployment) gece çalışır. Dağıtımı izleriz.", "ST-39", GLOSSARY), [])

    def test_first_use_in_english_sentence_does_not_hide_turkish_use(self):
        text = ("The deployment pipeline runs every night and nobody watches it closely.\n\n"
                "Dağıtım her gece çalışır. Deployment bitince test başlar.")
        fs = found(text, "ST-39", GLOSSARY)
        self.assertEqual([f["start"] for f in fs], [text.index("Deployment")])

    def test_turkish_casing_and_multiword(self):
        cfg = {"terimler": [{"terim": "İzleme", "esdeger": ["log  takibi"]}]}
        fs = found("İZLEME her gün yapılır. Log takibini de açın.", "ST-39", cfg)
        self.assertEqual([f["match"] for f in fs], ["Log takibini"])

    def test_only_turkish_endings_count(self):
        def cfg(terim, esdeger):
            return {"terimler": [{"terim": terim, "esdeger": esdeger}]}
        for text, c in (("Günlük kayıtları tutun. Logo değişti.", cfg("günlük", ["log"])),
                        ("Günlük kaydı tutulur. Login sayfası açılır.", cfg("günlük", ["log"])),
                        ("Dağıtım gece çalışır. Deployer servisi hazır.", GLOSSARY),
                        ("Testereyle odunu kestik. Sınamalar yarın başlar.", cfg("sınama", ["test"])),
                        ("Ağır bir gün oldu. Ağabeyim aradı. Network koptu.", cfg("ağ", ["network"])),
                        ("Bilgi verildi. Cihaz çalışır.", cfg("bilgi", ["ci"]))):
            self.assertEqual(found(text, "ST-39", c), [], text)
        fs = found("Günlük tutulur. Logu silin.", "ST-39", cfg("günlük", ["log"]))
        self.assertEqual([f["match"] for f in fs], ["Logu"])

    def test_suffix_chains_count_the_term(self):
        sunucu = {"terimler": [{"terim": "sunucu", "esdeger": ["server"]}]}
        for text, c, want in (
                ("Bu ayarı sunucudaki dosyaya yazın. Sonra server'ı yeniden başlatın.", sunucu, "server'ı"),
                ("Sunucumuzu güncelledik. Server'ı yeniden başlattık.", sunucu, "Server'ı"),
                ("Sunucularımızı güncelledik. Server'ı yeniden başlattık.", sunucu, "Server'ı"),
                ("Dağıtımlarımızda sorun çıktı. Deploy'u yarın yapacağız.", GLOSSARY, "Deploy'u")):
            self.assertEqual([f["match"] for f in found(text, "ST-39", c)], [want], text)

    def test_lint_rejects_malformed_glossary(self):
        with self.assertRaises(ValueError):
            engine.lint("Dağıtım gece çalışır.", config={"terimler": [{"terim": "dağıtım"}]})

    def test_check_config(self):
        engine.check_config(GLOSSARY)
        for bad in ({"terimler": {}}, {"terimler": [{"terim": "dağıtım"}]},
                    {"terimler": [{"terim": "", "esdeger": ["deploy"]}]},
                    {"terimler": [{"terim": "dağıtım", "esdeger": []}]},
                    {"terimler": [{"terim": "dağıtım", "esdeger": ["deploy", 3]}]}):
            with self.assertRaises(ValueError):
                engine.check_config(bad)

    def test_cli_reads_glossary_from_project_config(self):
        tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, tmp)
        with open(os.path.join(tmp, ".yontu.json"), "w", encoding="utf-8") as fh:
            json.dump(GLOSSARY, fh)
        path = os.path.join(tmp, "metin.md")
        with open(path, "w", encoding="utf-8") as fh:
            fh.write("Dağıtım gece çalışır. Deployment bitince test başlar.\n")
        env = dict(os.environ, PYTHONIOENCODING="utf-8")
        out = subprocess.run([sys.executable, os.path.join(SCRIPTS, "yontu"), "lint", path,
                              "--format", "json"], cwd=tmp, env=env, stdout=subprocess.PIPE,
                             stderr=subprocess.PIPE)
        ids = [f["id"] for f in json.loads(out.stdout.decode("utf-8"))["findings"]]
        self.assertIn("ST-39", ids)


class TestKarisikEk(unittest.TestCase):
    def test_apostrophe_and_joined(self):
        text = "Önce deploy'u başlatın. Deployu bitince bakın. Sonra deploy'u kapatın."
        fs = found(text, "ST-40")
        self.assertEqual([f["match"] for f in fs], ["Deployu"])

    def test_english_words_are_not_suffixes(self):
        for text in ("Önce deploy'u başlatın. Deployment bitince bakın.",
                     "Önce build'i alın. Builder hazır olunca bakın.",
                     "Bu dosya Can'ın. Canın sağ olsun.",
                     "Önce app'i kurun. Apple hesabıyla giriş yapın.",
                     "Bunu app'le yapın. Apple hesabınızla girin.",
                     "Hatayı log'da gördük. Login sayfası açılmadı.",
                     "Önce plug'ı takın. Sonra plugin yükleyin.",
                     "Veriyi met'e yazdık. Meta etiketleri eksik.",
                     "Önce deploy'u başlatın. Deployda hata çıktı."):
            self.assertEqual(found(text, "ST-40"), [], text)


if __name__ == "__main__":
    unittest.main()
