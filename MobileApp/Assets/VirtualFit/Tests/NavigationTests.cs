using System.Collections;
using System.Linq;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.SceneManagement;
using UnityEngine.TestTools;
using UnityEngine.UI;

namespace VirtualFit.Tests
{
    public sealed class NavigationTests
    {
        [UnityTest]
        public IEnumerator CatalogSelectionOpensPhotoPage()
        {
            yield return SceneManager.LoadSceneAsync("VirtualFit");
            yield return WaitForButton("Kıyafet Kataloğu");
            FindButton("Kıyafet Kataloğu").onClick.Invoke();
            yield return null;
            var dress = FindButton("Mürdüm elbise");
            Assert.That(dress, Is.Not.Null);
            Assert.That(dress.interactable);
            dress.onClick.Invoke();
            yield return null;
            Assert.That(FindButton("Kamerayı Aç"), Is.Not.Null);
            Assert.That(FindButton("Galeriden Seç"), Is.Not.Null);
            Assert.That(FindButton("Devam Et").interactable, Is.False);
        }

        [UnityTest]
        public IEnumerator SettingsAndHelpUseSafeAreaAndScrolling()
        {
            yield return SceneManager.LoadSceneAsync("VirtualFit");
            yield return WaitForButton("Ayarlar");
            FindButton("Ayarlar").onClick.Invoke();
            yield return null;
            Canvas.ForceUpdateCanvases();
            Assert.That(FindButton("Bağlantıyı Test Et"), Is.Not.Null);
            Assert.That(Object.FindObjectsByType<InputField>(FindObjectsSortMode.None), Has.Length.EqualTo(3));
            var scroll = Object.FindFirstObjectByType<ScrollRect>();
            Assert.That(scroll, Is.Not.Null);
            Assert.That(scroll.vertical && !scroll.horizontal);
            var safe = GameObject.Find("Güvenli alan").GetComponent<RectTransform>();
            if (Screen.width > 0 && Screen.height > 0)
            {
                Assert.That(safe.anchorMin.x, Is.EqualTo(Screen.safeArea.xMin / Screen.width));
                Assert.That(safe.anchorMax.y, Is.EqualTo(Screen.safeArea.yMax / Screen.height));
            }
            FindButton("‹").onClick.Invoke();
            yield return null;
            FindButton("Nasıl Kullanılır?").onClick.Invoke();
            yield return null;
            Assert.That(Object.FindObjectsByType<Text>(FindObjectsSortMode.None).Any(text => text.text.Contains("Beden ölçümü")));
        }

        [UnityTest]
        public IEnumerator ModelChoiceIsSavedAndFashnIsTheDefault()
        {
            string before = PlayerPrefs.HasKey("model") ? PlayerPrefs.GetString("model") : null;
            PlayerPrefs.DeleteKey("model");
            try
            {
                yield return SceneManager.LoadSceneAsync("VirtualFit");
                yield return WaitForButton("Ayarlar");
                FindButton("Ayarlar").onClick.Invoke();
                yield return null;
                Assert.That(Object.FindObjectsByType<Text>(FindObjectsSortMode.None).Any(text => text.text.StartsWith("Yüzü ve arka planı")));
                FindButton("FLUX").onClick.Invoke();
                yield return null;
                Assert.That(PlayerPrefs.GetString("model"), Is.EqualTo("flux"));
                Assert.That(Object.FindObjectsByType<Text>(FindObjectsSortMode.None).Any(text => text.text.StartsWith("Kumaş ve kıvrımlar")));
                FindButton("FASHN").onClick.Invoke();
                yield return null;
                Assert.That(PlayerPrefs.GetString("model"), Is.EqualTo("fashn"));
            }
            finally
            {
                if (before == null) PlayerPrefs.DeleteKey("model");
                else PlayerPrefs.SetString("model", before);
                PlayerPrefs.Save();
            }
        }

        [UnityTest]
        public IEnumerator TailscaleAddressIsAcceptedOnlyInTailscaleMode()
        {
            string[] keys = { "host", "port", "code", "tailscale-host", "tailscale-port", "tailscale-code" };
            var before = keys.Select(key => PlayerPrefs.HasKey(key) ? PlayerPrefs.GetString(key) : null).ToArray();
            int mode = PlayerPrefs.GetInt("tailscale");
            foreach (string key in keys) PlayerPrefs.DeleteKey(key);
            PlayerPrefs.SetInt("tailscale", 0);
            try
            {
                yield return SceneManager.LoadSceneAsync("VirtualFit");
                yield return WaitForButton("Ayarlar");
                FindButton("Ayarlar").onClick.Invoke();
                yield return null;
                TestConnection("100.127.255.254", "test-code");
                Assert.That(PlayerPrefs.HasKey("host"), Is.False);
                TestConnection("127.0.0.1", "local-code");
                Assert.That(PlayerPrefs.GetString("host"), Is.EqualTo("127.0.0.1"));

                FindButton("Tailscale").onClick.Invoke();
                yield return null;
                Assert.That(PlayerPrefs.GetInt("tailscale"), Is.Zero);
                foreach (string address in new[] { "192.168.1.5", "127.0.0.1", "100.63.0.1", "100.128.0.1", "8.8.8.8" })
                {
                    TestConnection(address, "test-code");
                    Assert.That(PlayerPrefs.HasKey("tailscale-host"), Is.False, address);
                }
                TestConnection("100.127.255.254", "");
                Assert.That(PlayerPrefs.HasKey("tailscale-host"), Is.False);
                TestConnection("100.127.255.254", "test-code");
                Assert.That(PlayerPrefs.GetInt("tailscale"), Is.EqualTo(1));
                Assert.That(PlayerPrefs.GetString("tailscale-host"), Is.EqualTo("100.127.255.254"));
                Assert.That(PlayerPrefs.GetString("host"), Is.EqualTo("127.0.0.1"));
                Assert.That(PlayerPrefs.GetString("code"), Is.EqualTo("local-code"));
            }
            finally
            {
                for (int i = 0; i < keys.Length; i++)
                    if (before[i] == null) PlayerPrefs.DeleteKey(keys[i]);
                    else PlayerPrefs.SetString(keys[i], before[i]);
                PlayerPrefs.SetInt("tailscale", mode);
                PlayerPrefs.Save();
            }
        }

        static void TestConnection(string host, string code)
        {
            var fields = Object.FindObjectsByType<InputField>(FindObjectsSortMode.None)
                .OrderBy(field => field.transform.GetSiblingIndex()).ToArray();
            fields[0].text = host;
            fields[2].text = code;
            FindButton("Bağlantıyı Test Et").onClick.Invoke();
        }

        static IEnumerator WaitForButton(string text)
        {
            float deadline = Time.realtimeSinceStartup + 9;
            while (Time.realtimeSinceStartup < deadline && FindButton(text) == null) yield return null;
            Assert.That(FindButton(text), Is.Not.Null);
        }

        static Button FindButton(string text) => Object.FindObjectsByType<Button>(FindObjectsSortMode.None)
            .FirstOrDefault(button => button.GetComponentInChildren<Text>().text == text);
    }
}
