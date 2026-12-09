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
